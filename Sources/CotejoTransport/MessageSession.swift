//
//  MessageSession.swift
//  Cotejo
//
//  Created by Kyuchul Kim on 2026-10-01.
//

import Foundation

/// Messages over a byte stream.
///
/// TCP delivers bytes, not messages: one write can arrive as three reads, and three
/// writes can arrive as one. A four byte length is what says where a message ends.
///
/// The frame carries a length and nothing else. Version, kind and request identity all
/// live inside the envelope, so wire vocabulary grows in one place rather than two.
public final class MessageSession: @unchecked Sendable {
  public enum Failure: Error, CustomStringConvertible {
    case messageTooLarge(Int)
    case concurrentReceive
    case timedOut

    public var description: String {
      switch self {
      case let .messageTooLarge(size): "A message of \(size) bytes exceeds the frame limit"
      case .concurrentReceive: "Only one reader may receive from a session at a time"
      case .timedOut: "The exchange did not finish before its deadline"
      }
    }
  }

  /// Stops a malformed length prefix from allocating without bound.
  ///
  /// A desynchronised stream is not something to recover from, so exceeding this closes
  /// the session rather than skipping the frame.
  public static let maximumMessageBytes = 32 * 1024 * 1024

  private let stream: any ByteStream
  private let receiveLock = NSLock()
  private var receiving = false

  public init(stream: any ByteStream) {
    self.stream = stream
  }

  public func close() {
    stream.close()
  }

  /// Sends one message as a four byte big endian length followed by the payload.
  public func send(_ message: Data) async throws {
    guard message.count <= Self.maximumMessageBytes else {
      throw Failure.messageTooLarge(message.count)
    }
    var frame = Data()
    withUnsafeBytes(of: UInt32(message.count).bigEndian) { frame.append(contentsOf: $0) }
    frame.append(message)
    try await stream.write(frame)
  }

  /// Reads one message.
  public func receive() async throws -> Data {
    try receiveLock.withLock {
      guard !receiving else { throw Failure.concurrentReceive }
      receiving = true
    }
    defer { receiveLock.withLock { receiving = false } }

    let header = try await stream.read(count: 4)
    // Byte at a time, so the header never has to be aligned to read.
    let length = header.reduce(UInt32(0)) { ($0 << 8) | UInt32($1) }
    guard length <= UInt32(Self.maximumMessageBytes) else {
      close()
      throw Failure.messageTooLarge(Int(length))
    }
    return try await stream.read(count: Int(length))
  }

  public func send(_ value: some Encodable) async throws {
    try await send(JSONEncoder().encode(value))
  }

  public func receive<Value: Decodable>(_ type: Value.Type) async throws -> Value {
    try await JSONDecoder().decode(type, from: receive())
  }

  /// Runs an exchange under a deadline, closing the session if it runs out.
  ///
  /// A handshake that hangs reads to a person as a dead tool, so it fails instead of
  /// waiting.
  public func withDeadline<Value: Sendable>(
    _ timeout: Duration = .seconds(10),
    _ operation: @escaping @Sendable () async throws -> Value
  ) async throws -> Value {
    try await withThrowingTaskGroup(of: Value.self) { group in
      group.addTask { [self] in
        try await withTaskCancellationHandler {
          try Task.checkCancellation()
          return try await operation()
        } onCancel: {
          close()
        }
      }
      group.addTask {
        try await Task.sleep(for: timeout)
        throw Failure.timedOut
      }
      defer { group.cancelAll() }
      return try await group.next()!
    }
  }
}
