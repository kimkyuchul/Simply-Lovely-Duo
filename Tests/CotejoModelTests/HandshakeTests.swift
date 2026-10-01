//
//  HandshakeTests.swift
//  Cotejo
//
//  Created by Kyuchul Kim on 2026-10-01.
//

import Foundation
import Testing

@testable import CotejoModel

@Suite("Handshake")
struct HandshakeTests {
  private func hello(
    version: Int = CotejoProtocol.version,
    bundleID: String = "com.example.app"
  ) -> Hello {
    Hello(
      protocolVersion: version,
      appBundleID: bundleID,
      appName: "Example",
      deviceName: "iPhone",
      sdkVersion: "0.1.0"
    )
  }

  @Test("A hello on the current protocol version is accepted")
  func acceptsMatchingVersion() {
    #expect(Ack.evaluate(hello()).accepted)
  }

  @Test("A hello on another protocol version is refused rather than negotiated")
  func refusesVersionMismatch() {
    let ack = Ack.evaluate(hello(version: CotejoProtocol.version + 1))
    #expect(!ack.accepted)
    #expect(ack.rejection == .unsupportedProtocolVersion)
  }

  @Test("A hello without a bundle identifier is refused")
  func refusesMissingIdentity() {
    let ack = Ack.evaluate(hello(bundleID: ""))
    #expect(!ack.accepted)
    #expect(ack.rejection == .missingAppIdentity)
  }
}
