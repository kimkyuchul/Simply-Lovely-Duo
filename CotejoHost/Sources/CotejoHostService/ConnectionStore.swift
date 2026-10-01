//
//  ConnectionStore.swift
//  Cotejo
//
//  Created by Kyuchul Kim on 2026-10-01.
//

import Foundation

/// What the Mac app renders.
///
/// The connection centre writes here and the UI reads. The UI owns no connection policy:
/// it never learns the port, the poll interval, or that there is a socket at all.
@MainActor
@Observable
public final class ConnectionStore {
  public private(set) var connections: [Connection] = []

  public init() {}

  public func insert(_ connection: Connection) {
    connections.append(connection)
  }

  public func replace(_ connection: Connection) {
    guard let index = connections.firstIndex(where: { $0.id == connection.id }) else { return }
    connections[index] = connection
  }

  public func remove(_ connection: Connection) {
    connections.removeAll { $0.id == connection.id }
  }
}
