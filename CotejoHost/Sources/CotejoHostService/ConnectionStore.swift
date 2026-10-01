//
//  ConnectionStore.swift
//  Cotejo
//
//  Created by Kyuchul Kim on 2026-10-01.
//

import Foundation

/// What the Mac app renders.
///
/// Nothing fills this yet. Dialling, the handshake and session keepalive land in this
/// module next, and they write here; the UI reads it and owns no connection policy.
@MainActor
@Observable
public final class ConnectionStore {
  public var connections: [Connection] = []

  public init() {}
}
