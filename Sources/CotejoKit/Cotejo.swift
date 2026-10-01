//
//  Cotejo.swift
//  Cotejo
//
//  Created by Kyuchul Kim on 2026-10-01.
//

import CotejoModel
import Foundation

/// The whole public surface of the SDK.
///
/// Nothing a person would call a feature lives here. This listens, handshakes, looks a
/// name up in a dictionary and sends the answer back. A feature arrives as a separate
/// product the app links and registers under a name, so adding one changes a value on
/// the wire rather than the wire itself.
///
/// There is no plugin protocol. The reason one would exist is to give a bundle of
/// features an identity that splits permission scopes and storage namespaces and
/// carries its own screen. Cotejo has none of the three, which leaves a protocol with a
/// single member, and a protocol with a single member is a function.
public enum Cotejo {
  /// The port the Mac dials.
  ///
  /// Chosen to sit clear of the other debug tools that may run on the same Mac.
  public static let defaultPort: UInt16 = 9989

  private static let runtime = Runtime()

  /// Registers one handler under one name.
  ///
  /// The SDK does not know what the name means and never will. Registering the same name
  /// twice replaces the handler.
  public static func handle(
    _ name: String,
    _ body: @escaping @Sendable (JSONValue) async throws -> JSONValue
  ) {
    runtime.register(name: name, body: body)
  }

  /// Starts listening.
  ///
  /// Passing `0` lets the kernel choose a port, which is what keeps a test from
  /// occupying the real one.
  public static func start(port: UInt16 = Cotejo.defaultPort) throws {
    try runtime.start(port: port)
  }

  public static func stop() {
    runtime.stop()
  }

  /// The port actually bound, or `nil` when not listening.
  public static var port: UInt16? { runtime.port }

  /// The names registered so far, sorted.
  ///
  /// Exposed because the invariant that matters most about this SDK is that it ships
  /// with none of them.
  public static var registeredNames: [String] { runtime.names }
}
