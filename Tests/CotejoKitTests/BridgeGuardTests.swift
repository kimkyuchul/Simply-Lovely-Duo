//
//  BridgeGuardTests.swift
//  Cotejo
//
//  Created by Kyuchul Kim on 2026-10-01.
//

import Testing
@testable import CotejoKit

@Suite("Bridge")
struct BridgeGuardTests {
  @Test("The SDK ships with no handlers")
  func shipsWithNoHandlers() {
    #expect(
      Cotejo.registeredNames.isEmpty,
      """
      No feature lives in the SDK. A handler registered here would make every app that \
      links Cotejo carry it, which is the thing this boundary exists to prevent. A \
      feature belongs in a separate product the app registers by name.
      """
    )
  }

  @Test("A name is opaque to the runtime")
  func treatsNamesAsOpaque() async throws {
    let runtime = Runtime()
    #expect(runtime.names.isEmpty)

    runtime.register(name: "screen.dump") { _ in .string("ok") }
    runtime.register(name: "불러도 되는 이름") { _ in .null }

    #expect(
      runtime.names == ["screen.dump", "불러도 되는 이름"],
      """
      The runtime looks a name up and nothing else. It does not parse it, namespace it, \
      or know what any of them mean.
      """
    )
  }

  @Test("Registering a name twice replaces the handler")
  func replacesOnReregister() async throws {
    let runtime = Runtime()
    runtime.register(name: "n") { _ in .number(1) }
    runtime.register(name: "n") { _ in .number(2) }

    #expect(runtime.names == ["n"])
  }
}
