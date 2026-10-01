//
//  Runtime.swift
//  Cotejo
//
//  Created by Kyuchul Kim on 2026-10-01.
//

import CotejoModel
import CotejoTransport
import Foundation

/// Listens, handshakes, routes by name.
///
/// A name is a dictionary key and nothing more. That is the whole reason the wire never
/// grows a sixth message when a feature is added.
final class Runtime: @unchecked Sendable {
  typealias Handler = @Sendable (JSONValue) async throws -> JSONValue

  private let lock = NSLock()
  private var handlers: [String: Handler] = [:]
  private var listener: SocketListener?
  private var acceptTask: Task<Void, Never>?
  /// Live sessions, so stopping closes them too. Closing only the listening socket would
  /// leave the Mac holding a connection to an SDK that is no longer running.
  private var sessions: [ObjectIdentifier: MessageSession] = [:]

  var port: UInt16? { lock.withLock { listener?.port } }

  var names: [String] { lock.withLock { handlers.keys.sorted() } }

  func register(name: String, body: @escaping Handler) {
    lock.withLock { handlers[name] = body }
  }

  func start(port: UInt16) throws {
    let listener = SocketListener(port: port)
    try listener.start()

    let existing: Task<Void, Never>? = lock.withLock {
      let previous = acceptTask
      self.listener?.stop()
      self.listener = listener
      acceptTask = Task { [weak self] in await self?.serve(listener) }
      return previous
    }
    existing?.cancel()
  }

  func stop() {
    let (task, open): (Task<Void, Never>?, [MessageSession]) = lock.withLock {
      listener?.stop()
      listener = nil
      let task = acceptTask
      acceptTask = nil
      let open = Array(sessions.values)
      sessions.removeAll()
      return (task, open)
    }
    task?.cancel()
    for session in open {
      session.close()
    }
  }

  private func serve(_ listener: SocketListener) async {
    do {
      for try await session in listener.sessions() {
        // One task per session so a slow handler on one connection cannot stall accept.
        Task { [weak self] in await self?.run(session) }
      }
    } catch {
      // The listener stopped. Nothing to recover: the Mac dials again.
    }
  }

  private func run(_ session: MessageSession) async {
    lock.withLock { sessions[ObjectIdentifier(session)] = session }
    defer {
      lock.withLock { sessions[ObjectIdentifier(session)] = nil }
      session.close()
    }
    do {
      try await session.send(Envelope(kind: .hello, encoding: Identity.hello()))

      let ack = try await session.withDeadline { try await session.receive(Envelope.self) }
      guard ack.kind == .ack, try ack.decode(Ack.self).accepted else { return }

      try await session.send(Envelope(kind: .register, encoding: Register(names: names)))

      while !Task.isCancelled {
        let envelope = try await session.receive(Envelope.self)
        guard envelope.kind == .invoke else { continue }
        let invoke = try envelope.decode(Invoke.self)
        // Answered off the read loop. Awaiting the handler here would let one slow name
        // hold up every other call on the session, which is the head of line blocking
        // that pairing answers by requestID exists to avoid.
        Task { [weak self] in
          guard let self else { return }
          let result = await answer(invoke)
          try? await session.send(Envelope(kind: .result, encoding: result))
        }
      }
    } catch {
      // A failed read is the only disconnect signal this transport has.
    }
  }

  private func answer(_ invoke: Invoke) async -> InvokeResult {
    guard let handler = lock.withLock({ handlers[invoke.name] }) else {
      return InvokeResult(
        requestID: invoke.requestID,
        failure: Failure(code: .nameNotFound, message: "No handler is registered for \(invoke.name)")
      )
    }
    do {
      return try await InvokeResult(requestID: invoke.requestID, output: handler(invoke.input))
    } catch {
      return InvokeResult(
        requestID: invoke.requestID,
        failure: Failure(code: .handlerFailed, message: String(describing: error))
      )
    }
  }
}
