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
/// stable identity for itself: simulators share the Mac's loopback, so the same bundle on
/// two simulators is two connections.
public struct Connection: Identifiable, Hashable, Sendable {
  public let id: UUID
  public let hello: Hello

  public init(id: UUID = UUID(), hello: Hello) {
    self.id = id
    self.hello = hello
  }
}
