//
//  SocketListener.swift
//  Cotejo
//
//  Created by Kyuchul Kim on 2026-10-01.
//

import Dispatch
import Foundation

/// Accepts connections on a loopback TCP port.
///
/// The socket roles are the reverse of the protocol roles: the app listens and the Mac
/// connects, even though the Mac drives the session. A usb tunnel can only reach a port
/// the device already opened, so starting this way means the second transport does not
/// need a different one.
public final class SocketListener: @unchecked Sendable {
  public enum Failure: Error, CustomStringConvertible {
    case cannotListen(String)
    case portTaken(UInt16)

    public var description: String {
      switch self {
      case let .cannotListen(reason): "Cannot listen for Cotejo connections: \(reason)"
      case let .portTaken(port): "Port \(port) is held by another listener"
      }
    }
  }

  private let lock = NSLock()
  private var descriptor: Int32 = -1
  private var acceptor: SocketAcceptor?
  private var storedPort: UInt16

  /// The port actually bound.
  ///
  /// Passing `0` asks the kernel for a free one and this is where it surfaces, so a test
  /// never has to occupy the real port while an app is running on it.
  public var port: UInt16 { lock.withLock { storedPort } }

  public init(port: UInt16) {
    storedPort = port
  }

  deinit { stop() }

  public func start() throws {
    try lock.withLock {
      guard descriptor < 0 else { return }
      try startLocked()
    }
  }

  public func stop() {
    lock.withLock { stopLocked() }
  }

  /// Connections as they arrive.
  public func sessions() -> AsyncThrowingStream<MessageSession, any Error> {
    guard let acceptor = lock.withLock({ self.acceptor }) else {
      return AsyncThrowingStream { $0.finish(throwing: Failure.cannotListen("The listener is not running")) }
    }
    return acceptor.sessions
  }

  private func startLocked() throws {
    try refuseWildcardHolder()

    descriptor = socket(AF_INET, SOCK_STREAM, 0)
    guard descriptor >= 0 else { throw Failure.cannotListen(reason()) }

    // Xcode restarts the app constantly, and without this every relaunch waits for the
    // previous socket to leave TIME_WAIT.
    var enabled: Int32 = 1
    setsockopt(descriptor, SOL_SOCKET, SO_REUSEADDR, &enabled, socklen_t(MemoryLayout<Int32>.size))
    setsockopt(descriptor, SOL_SOCKET, SO_NOSIGPIPE, &enabled, socklen_t(MemoryLayout<Int32>.size))

    var address = sockaddr_in()
    address.sin_family = sa_family_t(AF_INET)
    address.sin_port = storedPort.bigEndian
    // Never the wildcard. The SDK ships inside someone else's app, and a wildcard bind
    // would put a debug port in reach of every machine on the network.
    address.sin_addr.s_addr = INADDR_LOOPBACK.bigEndian

    let bound = withUnsafePointer(to: &address) {
      $0.withMemoryRebound(to: sockaddr.self, capacity: 1) {
        bind(descriptor, $0, socklen_t(MemoryLayout<sockaddr_in>.size))
      }
    }
    guard bound == 0 else {
      let reason = reason()
      stopLocked()
      throw Failure.cannotListen(reason)
    }

    guard listen(descriptor, 4) == 0 else {
      let reason = reason()
      stopLocked()
      throw Failure.cannotListen(reason)
    }

    if storedPort == 0 { storedPort = boundPort() }

    do {
      acceptor = try SocketAcceptor(descriptor: descriptor)
    } catch {
      stopLocked()
      throw error
    }
  }

  /// Refuses to start when something already holds the port on every interface.
  ///
  /// `SO_REUSEADDR` lets a loopback bind succeed in the shadow of a wildcard listener,
  /// which would leave the port exposed and this listener believing it is not. The probe
  /// binds the wildcard address without listening; the real listener stays loopback only.
  private func refuseWildcardHolder() throws {
    guard storedPort != 0 else { return }
    let probe = socket(AF_INET, SOCK_STREAM, 0)
    guard probe >= 0 else { throw Failure.cannotListen(reason()) }
    defer { Darwin.close(probe) }

    var enabled: Int32 = 1
    setsockopt(probe, SOL_SOCKET, SO_REUSEADDR, &enabled, socklen_t(MemoryLayout<Int32>.size))

    var address = sockaddr_in()
    address.sin_family = sa_family_t(AF_INET)
    address.sin_port = storedPort.bigEndian
    address.sin_addr.s_addr = INADDR_ANY

    let bound = withUnsafePointer(to: &address) {
      $0.withMemoryRebound(to: sockaddr.self, capacity: 1) {
        bind(probe, $0, socklen_t(MemoryLayout<sockaddr_in>.size))
      }
    }
    guard bound == 0 else { throw Failure.portTaken(storedPort) }
  }

  private func boundPort() -> UInt16 {
    var address = sockaddr_in()
    var size = socklen_t(MemoryLayout<sockaddr_in>.size)
    let read = withUnsafeMutablePointer(to: &address) {
      $0.withMemoryRebound(to: sockaddr.self, capacity: 1) { getsockname(descriptor, $0, &size) }
    }
    return read == 0 ? UInt16(bigEndian: address.sin_port) : storedPort
  }

  private func stopLocked() {
    if let acceptor {
      self.acceptor = nil
      descriptor = -1
      acceptor.close()
    } else if descriptor >= 0 {
      Darwin.close(descriptor)
      descriptor = -1
    }
  }

  private func reason() -> String {
    String(cString: strerror(errno))
  }
}

// MARK: - SocketAcceptor

/// Owns a listening descriptor and turns readiness into sessions.
private final class SocketAcceptor: @unchecked Sendable {
  let sessions: AsyncThrowingStream<MessageSession, any Error>
  private let continuation: AsyncThrowingStream<MessageSession, any Error>.Continuation
  private let source: any DispatchSourceRead

  /// Takes ownership of the descriptor only once initialisation succeeds.
  init(descriptor: Int32) throws {
    let flags = fcntl(descriptor, F_GETFL)
    guard flags >= 0, fcntl(descriptor, F_SETFL, flags | O_NONBLOCK) == 0 else {
      throw POSIXError(POSIXErrorCode(rawValue: errno) ?? .EIO)
    }

    let pair = AsyncThrowingStream<MessageSession, any Error>.makeStream(bufferingPolicy: .bufferingOldest(4))
    sessions = pair.stream
    continuation = pair.continuation

    let continuation = pair.continuation
    source = DispatchSource.makeReadSource(
      fileDescriptor: descriptor,
      queue: DispatchQueue(label: "dev.cotejo.accept")
    )
    source.setEventHandler { [weak self] in
      // Bounded, so one burst of connections cannot starve the queue.
      for _ in 0 ..< 16 {
        guard let self, !self.source.isCancelled else { return }
        let accepted = Darwin.accept(descriptor, nil, nil)
        if accepted < 0 {
          if errno == EINTR { continue }
          if errno == EAGAIN || errno == EWOULDBLOCK { return }
          continuation.finish(throwing: POSIXError(POSIXErrorCode(rawValue: errno) ?? .EIO))
          return
        }
        let session = MessageSession(stream: SocketStream(descriptor: accepted))
        switch continuation.yield(session) {
        case .enqueued: break
        default: session.close()
        }
      }
    }
    source.setCancelHandler { Darwin.close(descriptor) }
    continuation.onTermination = { [weak self] _ in self?.close() }
    source.resume()
  }

  deinit { close() }

  func close() {
    source.cancel()
    continuation.finish()
  }
}
