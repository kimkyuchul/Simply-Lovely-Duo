//
//  ExampleApp.swift
//  Cotejo
//
//  Created by Kyuchul Kim.
//

import SwiftUI
import UIKit

#if DEBUG
  import CotejoKit
#endif

@MainActor private var probeWindow: UIWindow?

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
        .task {
          // Snapshot mode. Channel-style: an environment variable decides what the launch
          // does, so a script can drive it without anyone navigating the app.
          if ProcessInfo.processInfo.environment["DUO_SWEEP"] == "1" {
            let dir = FileManager.default.urls(for: .documentDirectory, in: .userDomainMask)[0]
            probeWindow = await ScreenSweep.run(into: dir)
            return
          }
          guard ProcessInfo.processInfo.environment["DUO_SNAPSHOT"] == "1" else { return }
          let dir = FileManager.default.urls(for: .documentDirectory, in: .userDomainMask)[0]
          let names = PoseSnapshot.writeAll(OverflowDemo(), to: dir)
          print("[snapshot] wrote \(names.count): \(names.joined(separator: ", "))")
          print("[snapshot] dir \(dir.path)")
        }
    }
  }
}
