//
//  CotejoApp.swift
//  Cotejo
//
//  Created by Kyuchul Kim on 2026-10-01.
//

import CotejoHostService
import SwiftUI

@main
struct CotejoApp: App {
  @State private var store = ConnectionStore()
  private let center: ConnectionCenter

  init() {
    let store = ConnectionStore()
    _store = State(initialValue: store)
    center = ConnectionCenter(store: store)
  }

  var body: some Scene {
    WindowGroup {
      RootView(store: store)
        // Dialling starts with the window and never stops. An app restarted from Xcode
        // has to come back without the person restarting this one.
        .task { await center.start() }
    }
    .defaultSize(width: 900, height: 600)
  }
}
