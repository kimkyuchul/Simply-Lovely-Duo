//
//  EnvelopeTests.swift
//  Cotejo
//
//  Created by Kyuchul Kim on 2026-10-01.
//

import Foundation
import Testing

@testable import CotejoModel

@Suite("Envelope")
struct EnvelopeTests {
  @Test("A payload survives a round trip through an envelope")
  func payloadSurvivesRoundTrip() throws {
    let hello = Hello(
      appBundleID: "com.example.app",
      appName: "Example",
      deviceName: "iPhone",
      sdkVersion: "0.1.0"
    )
    let envelope = try Envelope(kind: .hello, encoding: hello)
    let decoded = try JSONDecoder().decode(Envelope.self, from: JSONEncoder().encode(envelope))

    #expect(decoded.kind == .hello)
    #expect(try decoded.decode(Hello.self) == hello)
  }

  @Test("Every JSON value survives a round trip")
  func jsonValueSurvivesRoundTrip() throws {
    let value = JSONValue.object([
      "null": .null,
      "bool": .bool(true),
      "number": .number(1.5),
      "string": .string("text"),
      "array": .array([.number(1), .string("two")]),
      "object": .object(["nested": .bool(false)]),
    ])
    let decoded = try JSONDecoder().decode(JSONValue.self, from: JSONEncoder().encode(value))

    #expect(decoded == value)
  }

  @Test("An invoke carries a name the protocol does not interpret")
  func invokeCarriesAnOpaqueName() throws {
    let invoke = Invoke(requestID: "r1", name: "screen.dump", input: .object(["limit": .number(50)]))
    let envelope = try Envelope(kind: .invoke, encoding: invoke)

    #expect(try envelope.decode(Invoke.self) == invoke)
  }
}
