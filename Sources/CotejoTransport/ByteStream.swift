//
//  ByteStream.swift
//  Cotejo
//
//  Created by Kyuchul Kim on 2026-10-01.
//

import Dispatch
import Foundation

/// A bidirectional stream of bytes.
///
/// Framing sits on top of this and never learns what carries the bytes, which is what
/// lets a usb tunnel replace a loopback socket without touching the message layer.
public protocol ByteStream: Sendable {
  func write(_ data: Data) async throws
  /// Reads exactly `count` bytes, or throws if the stream ends first.
  ///
  /// Exactness is what keeps framing small. A caller that asks for a four byte header
  /// gets four bytes or an error, never a partial buffer it has to remember.
  func read(count: Int) async throws -> Data
  func close()
}

// MARK: - SocketStream

/// A `ByteStream` over a connected socket.
///
/// `DispatchIO` already assembles short reads, so the exactness this protocol promises
/// costs nothing here.
public final class SocketStream: ByteStream, @unchecked Sendable {
  public enum Failure: Error, CustomStringConvertible {
    case closed

    public var description: String {
      switch self {
      case .closed: "The connection closed"
      }
    }
  }

  private let descriptor: Int32
  private let channel: DispatchIO
  private let queue = DispatchQueue(label: "dev.cotejo.socket")
  private let lock = NSLock()
  private var closed = false

  /// Takes ownership of a connected descriptor, including its eventual close.
  public init(descriptor: Int32) {
    self.descriptor = descriptor
    // Writing to a closed socket ends the process by default. A debug tool does not get
    // to kill its host app.
    var enabled: Int32 = 1
    setsockopt(descriptor, SOL_SOCKET, SO_NOSIGPIPE, &enabled, socklen_t(MemoryLayout<Int32>.size))
    channel = DispatchIO(type: .stream, fileDescriptor: descriptor, queue: queue) { _ in
      Darwin.close(descriptor)
    }
  }

  deinit { close() }

  public func close() {
    lock.withLock {
      guard !closed else { return }
      closed = true
      // Wakes pending I/O. DispatchIO releases the descriptor once its callbacks finish.
      shutdown(descriptor, SHUT_RDWR)
      channel.close(flags: .stop)
    }
  }

  public func write(_ data: Data) async throws {
    try await withTaskCancellationHandler {
      try Task.checkCancellation()
      try await withCheckedThrowingContinuation { (continuation: CheckedContinuation<Void, any Error>) in
        let bytes = data.withUnsafeBytes { DispatchData(bytes: $0) }
        channel.write(offset: 0, data: bytes, queue: queue) { done, _, error in
          guard done else { return }
          if error == 0 {
            continuation.resume()
          } else {
            continuation.resume(throwing: Failure.closed)
          }
        }
      }
    } onCancel: { close() }
  }

  public func read(count: Int) async throws -> Data {
    precondition(count >= 0)
    guard count > 0 else { return Data() }
    return try await withTaskCancellationHandler {
      try Task.checkCancellation()
      return try await withCheckedThrowingContinuation { (continuation: CheckedContinuation<Data, any Error>) in
        let buffer = ReadBuffer()
        channel.read(offset: 0, length: count, queue: queue) { done, bytes, error in
          if let bytes { buffer.data.append(contentsOf: bytes) }
          guard done else { return }
          if error == 0, buffer.data.count == count {
            continuation.resume(returning: buffer.data)
          } else {
            continuation.resume(throwing: Failure.closed)
          }
        }
      }
    } onCancel: { close() }
  }

  /// Accessed only by callbacks on the stream's serial queue.
  private final class ReadBuffer: @unchecked Sendable {
    var data = Data()
  }
}
