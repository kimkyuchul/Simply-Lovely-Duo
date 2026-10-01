//
//  Envelope.swift
//  Cotejo
//
//  Created by Kyuchul Kim on 2026-10-01.
//

import Foundation

/// The single source of truth for the wire protocol.
///
/// Cotejo speaks exactly one version. A mismatch fails the connection rather than
/// negotiating, so a stale app cannot half work against a newer host.
public enum CotejoProtocol {
  public static let version = 1

  public static func isSupported(version: Int) -> Bool {
    version == Self.version
  }
}

/// The wrapper every message travels in.
///
/// Every kind here is about the session in general. No feature gets its own kind: a
/// feature is a named handler, and what it sends travels inside `invoke` and `result`.
/// That is what keeps the SDK a bridge rather than a bag of features.
public struct Envelope: Hashable, Sendable, Codable {
  public enum Kind: String, Sendable, Codable, CaseIterable {
    /// App to host, once per connection. The app speaks first because it is the side
    /// that knows its own identity.
    case hello
    /// Host to app. Accept or refuse.
    case ack
    /// App to host. The names this app answers.
    case register
    /// Host to app. Call one name.
    case invoke
    /// App to host. The answer to an invoke.
    case result
  }

  public let kind: Kind
  public let payload: JSONValue

  public init(kind: Kind, payload: JSONValue) {
    self.kind = kind
    self.payload = payload
  }

  public init(kind: Kind, encoding value: some Encodable) throws {
    let data = try JSONEncoder().encode(value)
    try self.init(kind: kind, payload: JSONDecoder().decode(JSONValue.self, from: data))
  }

  public func decode<Value: Decodable>(_ type: Value.Type) throws -> Value {
    try JSONDecoder().decode(type, from: JSONEncoder().encode(payload))
  }
}
