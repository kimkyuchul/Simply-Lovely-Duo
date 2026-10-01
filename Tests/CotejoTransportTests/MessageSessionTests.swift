//
//  MessageSessionTests.swift
//  Cotejo
//
//  Created by Kyuchul Kim on 2026-10-01.
//

import Foundation
import Testing
@testable import CotejoTransport

@Suite("Message session")
struct MessageSessionTests {
  /// A stream that hands back whatever it was given, in pieces of a chosen size.
  ///
  /// A socket is free to split a write across reads, so framing has to work when it
  /// does. This makes that the normal case rather than a race to hope for.
  private final class ChunkedStream: ByteStream, @unchecked Sendable {
    private let lock = NSLock()
    private var buffer = Data()
    private let chunk: Int

    init(chunk: Int) { self.chunk = chunk }

    func write(_ data: Data) async throws {
      lock.withLock { buffer.append(data) }
    }

    func read(count: Int) async throws -> Data {
      var out = Data()
      while out.count < count {
        let taken: Data = lock.withLock {
          let size = min(chunk, count - out.count, buffer.count)
          guard size > 0 else { return Data() }
          let slice = buffer.prefix(size)
          buffer.removeFirst(size)
          return Data(slice)
        }
        guard !taken.isEmpty else { throw SocketStream.Failure.closed }
        out.append(taken)
      }
      return out
    }

    func close() {}
  }

  @Test("A message survives being split across reads")
  func reassemblesSplitMessage() async throws {
    let session = MessageSession(stream: ChunkedStream(chunk: 3))
    let message = Data(#"{"kind":"hello","payload":{"appName":"Demo"}}"#.utf8)

    try await session.send(message)

    #expect(try await session.receive() == message)
  }

  @Test("Messages keep their boundaries when several are queued")
  func keepsBoundariesBetweenMessages() async throws {
    let session = MessageSession(stream: ChunkedStream(chunk: 4096))
    let messages = [Data("one".utf8), Data(), Data(repeating: 0x41, count: 5000)]

    for message in messages {
      try await session.send(message)
    }

    for message in messages {
      #expect(try await session.receive() == message)
    }
  }

  @Test("A length prefix past the cap closes the session instead of allocating")
  func refusesAnOversizedLengthPrefix() async throws {
    let stream = ChunkedStream(chunk: 4096)
    let session = MessageSession(stream: stream)
    var frame = Data()
    withUnsafeBytes(of: UInt32(0xFFFF_FFFF).bigEndian) { frame.append(contentsOf: $0) }
    try await stream.write(frame)

    await #expect(
      throws: MessageSession.Failure.self,
      """
      A bogus length prefix must not be trusted. Reading it as a size would ask for four \
      gigabytes on a stream that has already desynchronised.
      """
    ) {
      try await session.receive()
    }
  }

  @Test("Sending more than the cap fails before anything reaches the wire")
  func refusesAnOversizedMessage() async throws {
    let session = MessageSession(stream: ChunkedStream(chunk: 4096))

    await #expect(throws: MessageSession.Failure.self) {
      try await session.send(Data(repeating: 0, count: MessageSession.maximumMessageBytes + 1))
    }
  }
}
