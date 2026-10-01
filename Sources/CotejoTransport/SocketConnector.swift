//
//  SocketConnector.swift
//  Cotejo
//
//  Created by Kyuchul Kim on 2026-10-01.
//

import Dispatch
import Foundation

/// Dials a listening socket.
///
/// A closed loopback port answers `ECONNREFUSED` at once, which is what makes polling
/// for an app cheap enough to do every couple of seconds forever.
public enum SocketConnector {
  /// Connects to a loopback port.
  public static func connect(port: UInt16, timeout: Duration = .seconds(10)) async throws -> MessageSession {
    var address = sockaddr_in()
    address.sin_family = sa_family_t(AF_INET)
    address.sin_port = port.bigEndian
    address.sin_addr.s_addr = INADDR_LOOPBACK.bigEndian

    let stream = try await connect(
      address: withUnsafeBytes(of: &address) { Data($0) },
      domain: AF_INET,
      timeout: timeout
    )
    return MessageSession(stream: stream)
  }

  private static func connect(address: Data, domain: Int32, timeout: Duration) async throws -> SocketStream {
    let attempt = try Attempt(domain: domain)
    return try await withThrowingTaskGroup(of: SocketStream.self) { group in
      group.addTask {
        try await withTaskCancellationHandler {
          let stream = try await attempt.connect(address: address)
          if Task.isCancelled {
            stream.close()
            throw CancellationError()
          }
          return stream
        } onCancel: { attempt.cancel() }
      }
      group.addTask {
        try await Task.sleep(for: timeout)
        throw POSIXError(.ETIMEDOUT)
      }
      defer { group.cancelAll() }
      return try await group.next()!
    }
  }
}

// MARK: - Attempt

/// One nonblocking connect.
///
/// A nonblocking connect returns `EINPROGRESS` immediately and finishes later, and the
/// moment it becomes writable is the moment it finished. Whether it succeeded is a
/// separate question that only `SO_ERROR` answers.
private final class Attempt: @unchecked Sendable {
  private let descriptor: Int32
  private let source: any DispatchSourceWrite
  private let lock = NSLock()
  private var continuation: CheckedContinuation<SocketStream, any Error>?
  private var finished = false
  private let ownership = Ownership()

  init(domain: Int32) throws {
    let descriptor = socket(domain, SOCK_STREAM, 0)
    guard descriptor >= 0 else { throw POSIXError(POSIXErrorCode(rawValue: errno) ?? .EIO) }
    self.descriptor = descriptor

    guard fcntl(descriptor, F_SETFL, fcntl(descriptor, F_GETFL) | O_NONBLOCK) == 0 else {
      let error = POSIXError(POSIXErrorCode(rawValue: errno) ?? .EIO)
      Darwin.close(descriptor)
      throw error
    }

    source = DispatchSource.makeWriteSource(
      fileDescriptor: descriptor,
      queue: DispatchQueue(label: "dev.cotejo.connect")
    )
    // Once the descriptor belongs to a stream, closing it here would close it twice.
    let ownership = ownership
    source.setCancelHandler {
      if !ownership.lock.withLock({ ownership.transferred }) { Darwin.close(descriptor) }
    }
  }

  func connect(address: Data) async throws -> SocketStream {
    try await withCheckedThrowingContinuation { continuation in
      lock.withLock {
        guard !finished else {
          continuation.resume(throwing: CancellationError())
          return
        }
        self.continuation = continuation

        let result = address.withUnsafeBytes { bytes in
          Darwin.connect(
            descriptor,
            bytes.baseAddress!.assumingMemoryBound(to: sockaddr.self),
            socklen_t(bytes.count)
          )
        }
        if result == 0 {
          finishLocked(error: nil)
          return
        }
        guard errno == EINPROGRESS else {
          finishLocked(error: POSIXError(POSIXErrorCode(rawValue: errno) ?? .EIO))
          return
        }
        source.setEventHandler { [weak self] in self?.ready() }
        source.resume()
      }
    }
  }

  func cancel() {
    lock.withLock {
      guard !finished else { return }
      finishLocked(error: CancellationError())
    }
  }

  private func ready() {
    lock.withLock {
      guard !finished else { return }
      var error: Int32 = 0
      var length = socklen_t(MemoryLayout<Int32>.size)
      if getsockopt(descriptor, SOL_SOCKET, SO_ERROR, &error, &length) != 0 { error = errno }
      finishLocked(error: error == 0 ? nil : POSIXError(POSIXErrorCode(rawValue: error) ?? .EIO))
    }
  }

  private func finishLocked(error: (any Error)?) {
    finished = true
    if let error {
      continuation?.resume(throwing: error)
    } else {
      ownership.lock.withLock { ownership.transferred = true }
      continuation?.resume(returning: SocketStream(descriptor: descriptor))
    }
    continuation = nil
    source.cancel()
    // Idempotent, and needed when the source is cancelled before it ever started.
    source.activate()
  }

  private final class Ownership: @unchecked Sendable {
    let lock = NSLock()
    var transferred = false
  }
}
