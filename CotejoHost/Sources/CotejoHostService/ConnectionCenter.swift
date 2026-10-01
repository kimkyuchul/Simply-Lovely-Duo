//
//  ConnectionCenter.swift
//  Cotejo
//
//  Created by Kyuchul Kim on 2026-10-01.
//

import CotejoModel
import CotejoTransport
import Foundation

/// Finds apps and keeps a session with each one.
///
/// It does not look for simulators and never calls `simctl`. The unit of discovery is an
/// app that turned a listener on, so an app without the SDK is invisible and the one
/// that has it appears by connecting. That is also why there is no app picker.
public actor ConnectionCenter {
  private let store: ConnectionStore
  private let port: UInt16
  private let interval: Duration
  private let deadline: Duration

  private var task: Task<Void, Never>?
  private var session: MessageSession?
  private var connection: Connection?
  private var pending: [String: CheckedContinuation<InvokeResult, any Error>] = [:]

  public init(
    store: ConnectionStore,
    port: UInt16 = 9989,
    interval: Duration = .seconds(2),
    deadline: Duration = .seconds(10)
  ) {
    self.store = store
    self.port = port
    self.interval = interval
    self.deadline = deadline
  }

  public func start() {
    guard task == nil else { return }
    task = Task { [weak self] in await self?.poll() }
  }

  public func stop() async {
    task?.cancel()
    task = nil
    await drop()
  }

  /// Calls a name on the connected app.
  ///
  /// Every way this can fail ends in an error rather than a wait. Nothing connected
  /// fails at once, a handler that never answers fails at the deadline, and a lost
  /// connection fails the moment the read does. A call that hangs instead reads to a
  /// person as a dead Mac app, which is the thing this is written to avoid.
  ///
  /// The deadline gives up on the call, not on the app. A slow handler is not a dead
  /// app: dropping the session would take every other name down with it and make the
  /// app vanish from the list and come back.
  public func invoke(_ name: String, input: JSONValue = .object([:])) async throws -> JSONValue {
    guard let session else {
      throw Failure(code: .disconnected, message: "No app is connected")
    }
    let requestID = UUID().uuidString
    try await session.send(Envelope(kind: .invoke, encoding: Invoke(requestID: requestID, name: name, input: input)))

    let expiry = Task { [weak self] in
      try await Task.sleep(for: self?.deadline ?? .seconds(10))
      await self?.expire(requestID, name: name)
    }
    defer { expiry.cancel() }

    let result = try await withCheckedThrowingContinuation { continuation in
      pending[requestID] = continuation
    }
    if let failure = result.failure { throw failure }
    return result.output ?? .null
  }

  /// Gives up on one call that never came back.
  ///
  /// Dropping the entry first is what keeps a late answer from resuming a continuation
  /// that has already been resumed.
  private func expire(_ requestID: String, name: String) {
    pending.removeValue(forKey: requestID)?.resume(
      throwing: Failure(code: .timeout, message: "\(name) did not answer within \(deadline)")
    )
  }

  /// Dials forever.
  ///
  /// A closed loopback port refuses immediately, so this costs close to nothing. It
  /// never gives up because Xcode restarts the app constantly, and giving up would mean
  /// a person has to restart the Mac app to see theirs again.
  private func poll() async {
    while !Task.isCancelled {
      if session == nil {
        if let opened = try? await SocketConnector.connect(port: port, timeout: interval) {
          await accept(opened)
        }
      }
      try? await Task.sleep(for: interval)
    }
  }

  private func accept(_ session: MessageSession) async {
    do {
      let hello = try await session.withDeadline { try await session.receive(Envelope.self) }
      guard hello.kind == .hello else { throw Failure(code: .handlerFailed, message: "Expected a hello") }

      let identity = try hello.decode(Hello.self)
      let ack = Ack.evaluate(identity)
      try await session.send(Envelope(kind: .ack, encoding: ack))
      guard ack.accepted else {
        session.close()
        return
      }

      // The Mac assigns the identifier. An app cannot know a stable one for itself.
      let connection = Connection(hello: identity)
      self.session = session
      self.connection = connection
      await store.insert(connection)

      Task { [weak self] in await self?.read(session) }
    } catch {
      session.close()
    }
  }

  private func read(_ session: MessageSession) async {
    do {
      while !Task.isCancelled {
        let envelope = try await session.receive(Envelope.self)
        switch envelope.kind {
        case .register:
          try await note(names: envelope.decode(Register.self).names, from: session)
        case .result:
          try settle(envelope.decode(InvokeResult.self), from: session)
        default:
          continue
        }
      }
    } catch {
      await forget(session)
    }
  }

  private func note(names: [String], from session: MessageSession) async {
    // The session may already have been replaced by a reconnect.
    guard session === self.session, var connection else { return }
    connection.names = names
    self.connection = connection
    await store.replace(connection)
  }

  private func settle(_ result: InvokeResult, from session: MessageSession) {
    guard session === self.session else { return }
    pending.removeValue(forKey: result.requestID)?.resume(returning: result)
  }

  /// Forgets a session only if it is still the one being held.
  ///
  /// A reconnect can install a new session before the old one notices it died, and
  /// without this check the old one's cleanup would erase the live connection.
  private func forget(_ session: MessageSession) async {
    guard session === self.session else { return }
    await drop()
  }

  private func drop() async {
    session?.close()
    session = nil
    for continuation in pending.values {
      continuation.resume(throwing: Failure(code: .disconnected, message: "The app disconnected"))
    }
    pending.removeAll()
    if let connection {
      await store.remove(connection)
      self.connection = nil
    }
  }
}
