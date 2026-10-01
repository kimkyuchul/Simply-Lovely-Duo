//
//  ConnectionTests.swift
//  Cotejo
//
//  Created by Kyuchul Kim on 2026-10-01.
//

import CotejoKit
import CotejoModel
import Foundation
import Testing
@testable import CotejoHostService

/// The SDK and the host, over a real loopback socket, in one process.
///
/// Both halves are the shipping code. A stub on either side would prove that the test
/// agrees with itself rather than that the two sides agree with each other.
@Suite("Connection", .serialized)
struct ConnectionTests {
  /// A test bundle has no bundle identifier, and the handshake refuses an app that
  /// cannot say who it is. The environment fallback exists for exactly this.
  private func identifyTestBundle() {
    setenv("COTEJO_APP_BUNDLE_ID", "dev.cotejo.tests", 1)
  }

  private func connected(
    deadline: Duration = .seconds(10)
  ) async throws -> (center: ConnectionCenter, store: ConnectionStore, port: UInt16) {
    Cotejo.stop()
    identifyTestBundle()
    try Cotejo.start(port: 0)
    let port = try #require(Cotejo.port)
    let store = await ConnectionStore()
    let center = ConnectionCenter(
      store: store,
      port: port,
      interval: .milliseconds(100),
      deadline: deadline
    )
    await center.start()
    try await waitUntil { await !store.connections.isEmpty }
    return (center, store, port)
  }

  private func waitUntil(
    _ limit: Duration = .seconds(5),
    _ condition: @Sendable () async -> Bool
  ) async throws {
    let deadline = ContinuousClock.now + limit
    while ContinuousClock.now < deadline {
      if await condition() { return }
      try await Task.sleep(for: .milliseconds(20))
    }
    Issue.record("The condition did not hold within \(limit)")
  }

  @Test("An app that starts the SDK appears in the connection list")
  func appearsOnConnect() async throws {
    let (center, store, _) = try await connected()
    defer { Cotejo.stop() }

    let connections = await store.connections
    #expect(connections.count == 1)
    #expect(connections.first?.hello.appBundleID == "dev.cotejo.tests")
    await center.stop()
  }

  @Test("A registered name is reachable by that name and by no other")
  func routesByName() async throws {
    Cotejo.handle("echo") { input in input }
    let (center, store, _) = try await connected()
    defer { Cotejo.stop() }
    try await waitUntil { await store.connections.first?.names.contains("echo") == true }

    let answer = try await center.invoke("echo", input: .object(["x": .number(7)]))
    #expect(answer == .object(["x": .number(7)]))

    let unknown = "nothing.registered"
    await #expect(throws: Failure.self) {
      try await center.invoke(unknown)
    }
    await center.stop()
  }

  @Test("A handler that throws comes back as a failure, not a dropped call")
  func reportsHandlerFailure() async throws {
    struct Boom: Error {}
    Cotejo.handle("boom") { _ in throw Boom() }
    let (center, store, _) = try await connected()
    defer { Cotejo.stop() }
    try await waitUntil { await store.connections.first?.names.contains("boom") == true }

    await #expect(throws: Failure.self) {
      try await center.invoke("boom")
    }
    await center.stop()
  }

  @Test("Stopping the app empties the list, and starting it again refills it")
  func reconnectsWithoutRestartingTheHost() async throws {
    let (center, store, port) = try await connected()
    defer { Cotejo.stop() }

    Cotejo.stop()
    try await waitUntil { await store.connections.isEmpty }

    // The same port, as if Xcode had relaunched the app.
    try Cotejo.start(port: port)
    try await waitUntil(.seconds(10)) { await !store.connections.isEmpty }
    await center.stop()
  }

  @Test("An app that cannot say who it is does not get a session")
  func refusesAnAppWithoutIdentity() async throws {
    Cotejo.stop()
    unsetenv("COTEJO_APP_BUNDLE_ID")
    try Cotejo.start(port: 0)
    let port = try #require(Cotejo.port)
    let store = await ConnectionStore()
    let center = ConnectionCenter(store: store, port: port, interval: .milliseconds(100))
    await center.start()
    defer { Cotejo.stop() }

    try await Task.sleep(for: .seconds(1))
    let connections = await store.connections
    #expect(connections.isEmpty)
    await center.stop()
  }

  @Test("A handler that never answers gives up the call, not the app")
  func givesUpOnASilentHandler() async throws {
    Cotejo.handle("silent") { _ in
      try await Task.sleep(for: .seconds(60))
      return .null
    }
    Cotejo.handle("quick") { _ in .string("here") }
    let (center, store, _) = try await connected(deadline: .milliseconds(300))
    defer { Cotejo.stop() }
    try await waitUntil { await store.connections.first?.names.contains("silent") == true }

    let failure = await #expect(throws: Failure.self) {
      try await center.invoke("silent")
    }
    #expect(failure?.code == .timeout)

    // The app is still there, and every other name still answers. A slow handler is not
    // a dead app, so the session outlives the call that gave up on it.
    #expect(await store.connections.count == 1)
    #expect(try await center.invoke("quick") == .string("here"))
    await center.stop()
  }

  @Test("Concurrent calls come back to the caller that asked, intact")
  func pairsConcurrentCallsByRequest() async throws {
    // Slowest first on purpose. If answers were ordered by arrival rather than paired by
    // requestID, this is the shape that would mismatch them.
    for index in 0 ..< 8 {
      Cotejo.handle("n\(index)") { _ in
        try await Task.sleep(for: .milliseconds((8 - index) * 20))
        return .string(String(repeating: "\(index)", count: 1000))
      }
    }
    let (center, store, _) = try await connected()
    defer { Cotejo.stop() }
    try await waitUntil { await store.connections.first?.names.contains("n7") == true }

    let answers = try await withThrowingTaskGroup(of: (Int, JSONValue).self) { group in
      for index in 0 ..< 8 {
        group.addTask { try await (index, center.invoke("n\(index)")) }
      }
      return try await group.reduce(into: [Int: JSONValue]()) { $0[$1.0] = $1.1 }
    }

    for index in 0 ..< 8 {
      #expect(
        answers[index] == .string(String(repeating: "\(index)", count: 1000)),
        """
        Answers are paired by requestID, never by the order they arrive. A payload that \
        comes back under the wrong call means frames interleaved on the wire.
        """
      )
    }
    await center.stop()
  }

  @Test("A call with nothing connected fails at once instead of hanging")
  func failsFastWhenDisconnected() async throws {
    let store = await ConnectionStore()
    let center = ConnectionCenter(store: store, port: 1, interval: .seconds(60))

    await #expect(throws: Failure.self) {
      try await center.invoke("anything")
    }
  }
}
