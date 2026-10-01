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

  @Test("An integer-valued number does not decode as a bool")
  func numbersDoNotCollapseIntoBools() throws {
    // `JSONValue` decodes by trying each case in order, so the order is load-bearing.
    // Reordering the chain would turn `1` into `true`.
    for value in [JSONValue.number(0), .number(1), .bool(false), .bool(true)] {
      let decoded = try JSONDecoder().decode(JSONValue.self, from: JSONEncoder().encode(value))
      #expect(decoded == value, "\(value) changed case through a round trip")
    }
  }

  @Test("A number keeps integer precision up to 2^53")
  func numbersKeepPrecisionWithinDoubleRange() throws {
    let largest = JSONValue.number(9_007_199_254_740_992)
    let decoded = try JSONDecoder().decode(JSONValue.self, from: JSONEncoder().encode(largest))

    #expect(decoded == largest)
  }

  @Test("An invoke carries a name the protocol does not interpret")
  func invokeCarriesAnOpaqueName() throws {
    let invoke = Invoke(requestID: "r1", name: "screen.dump", input: .object(["limit": .number(50)]))
    let envelope = try Envelope(kind: .invoke, encoding: invoke)

    #expect(try envelope.decode(Invoke.self) == invoke)
  }
}
