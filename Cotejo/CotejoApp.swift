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

  var body: some Scene {
    WindowGroup {
      RootView(store: store)
    }
    .defaultSize(width: 900, height: 600)
  }
}
