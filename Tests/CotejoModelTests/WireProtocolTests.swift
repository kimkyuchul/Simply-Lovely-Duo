//
//  WireProtocolTests.swift
//  Cotejo
//
//  Created by Kyuchul Kim on 2026-10-01.
//

import Testing

@testable import CotejoModel

/// Invariants of the wire protocol.
///
/// These fail when the shape of the protocol drifts, not when a behavior is wrong. A
/// feature is a registered name, never a new message, so the set of message kinds is
/// fixed and a change to it is a design error rather than a new capability.
@Suite("Wire protocol")
struct WireProtocolTests {
  @Test("The protocol defines exactly five message kinds")
  func messageKindsAreFixed() {
    #expect(
      Envelope.Kind.allCases.count == 5,
      """
      A feature does not get its own wire message. Adding a sixth kind means a feature \
      leaked into the protocol; it belongs in the name carried by `invoke` instead.
      """
    )
  }

  @Test("Only one protocol version is accepted")
  func versionIsNotNegotiated() {
    #expect(CotejoProtocol.isSupported(version: CotejoProtocol.version))
    #expect(!CotejoProtocol.isSupported(version: CotejoProtocol.version + 1))
    #expect(!CotejoProtocol.isSupported(version: CotejoProtocol.version - 1))
  }
}
