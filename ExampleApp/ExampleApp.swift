//
//  ExampleApp.swift
//  Cotejo
//
//  Created by Kyuchul Kim on 2026-10-01.
//

import SwiftUI

#if DEBUG
  import CotejoKit
#endif

@main
struct ExampleApp: App {
  init() {
    // Every Cotejo call sits behind DEBUG, so the listener and this handler are absent
    // from a Release binary rather than merely unreachable in one.
    #if DEBUG
      Cotejo.handle("example.echo") { input in input }
      try? Cotejo.start()
    #endif
  }

  var body: some Scene {
    WindowGroup {
      ContentView()
    }
  }
}
