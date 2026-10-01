//
//  Connection.swift
//  Cotejo
//
//  Created by Kyuchul Kim on 2026-10-01.
//

import CotejoModel
import Foundation

/// One app the Mac is holding a session with.
///
/// The identifier is assigned here rather than reported by the app. An app cannot know a
/// stable identity for itself: simulators share the Mac's loopback, so the same bundle
/// on two simulators is two connections.
public struct Connection: Identifiable, Hashable, Sendable {
  public let id: UUID
  public let hello: Hello
  /// The names this app answers. Their meaning is the app's business, not the host's.
  public var names: [String]

  public init(id: UUID = UUID(), hello: Hello, names: [String] = []) {
    self.id = id
    self.hello = hello
    self.names = names
  }
}
