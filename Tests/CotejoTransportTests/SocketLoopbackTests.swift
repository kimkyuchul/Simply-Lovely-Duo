//
//  SocketLoopbackTests.swift
//  Cotejo
//
//  Created by Kyuchul Kim on 2026-10-01.
//

import Foundation
import Testing
@testable import CotejoTransport

/// Everything here runs over a real socket, because the parts worth doubting are the
/// ones a stub would paper over: short reads, refused dials, and who closes a
/// descriptor.
@Suite("Socket loopback", .serialized)
struct SocketLoopbackTests {
  @Test("Port zero binds a free port and reports the one it got")
  func reportsTheBoundPort() throws {
    let listener = SocketListener(port: 0)
    try listener.start()
    defer { listener.stop() }

    #expect(
      listener.port != 0,
      """
      A test that occupies the real port cannot run while an app is using it. Binding \
      zero and recovering the choice is what keeps the two independent.
      """
    )
  }

  @Test("A dial to a port nothing listens on fails rather than hanging")
  func refusesWhenNobodyListens() async throws {
    let listener = SocketListener(port: 0)
    try listener.start()
    let free = listener.port
    listener.stop()

    await #expect(throws: (any Error).self) {
      _ = try await SocketConnector.connect(port: free, timeout: .seconds(2))
    }
  }

  @Test("A message crosses a real socket in both directions")
  func carriesMessagesBothWays() async throws {
    let listener = SocketListener(port: 0)
    try listener.start()
    defer { listener.stop() }

    async let accepted: MessageSession = {
      var iterator = listener.sessions().makeAsyncIterator()
      guard let session = try await iterator.next() else { throw SocketStream.Failure.closed }
      return session
    }()

    let client = try await SocketConnector.connect(port: listener.port)
    let server = try await accepted
    defer {
      client.close()
      server.close()
    }

    let hello = Data(#"{"kind":"hello"}"#.utf8)
    try await client.send(hello)
    #expect(try await server.receive() == hello)

    let ack = Data(#"{"kind":"ack"}"#.utf8)
    try await server.send(ack)
    #expect(try await client.receive() == ack)
  }

  @Test("A closed peer surfaces as a read failure, which is the only disconnect signal")
  func reportsDisconnectAsAReadFailure() async throws {
    let listener = SocketListener(port: 0)
    try listener.start()
    defer { listener.stop() }

    async let accepted: MessageSession = {
      var iterator = listener.sessions().makeAsyncIterator()
      guard let session = try await iterator.next() else { throw SocketStream.Failure.closed }
      return session
    }()

    let client = try await SocketConnector.connect(port: listener.port)
    let server = try await accepted
    client.close()

    await #expect(
      throws: (any Error).self,
      """
      Loopback has no attach or detach event, so a failed read is the only way a session \
      learns the other side is gone.
      """
    ) {
      try await server.receive()
    }
  }

  @Test("A second listener on a taken port is refused")
  func refusesATakenPort() async throws {
    let first = SocketListener(port: 0)
    try first.start()
    defer { first.stop() }

    let second = SocketListener(port: first.port)
    #expect(throws: SocketListener.Failure.self) {
      try second.start()
    }
  }
}
