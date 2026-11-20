//  DuoScreens.swift
//
//  The screens to shoot. This is the only file that differs per app, and the only one to
//  write. DuoSweep.swift stays as it was copied.
//
//  Each entry stands one screen up directly, so nothing navigates to it: no login, no tab
//  taps, no data loading. A screen that cannot be stood up does not belong here. Record it
//  in the map with the reason instead of standing up something that is not the screen.

import SwiftUI
import UIKit

// MARK: - DuoSweep + screens

extension DuoSweep {
  static let screens: [Screen] = [
    // UIKit
    // Screen(name: "<name>") { <ViewController construction> },

    // SwiftUI
    // Screen(name: "<name>") { UIHostingController(rootView: <View construction>) },

    // A sheet or an alert is not a screen. Presented over the screen it opens from, it
    // resolves its height against that window and leaves part of the host visible. Put in as
    // a root it renders full size, with no detent and nothing behind it, which is a picture
    // of something the app never shows.
    //
    // Screen(name: "<name>", make: { <host construction> }) { host in
    //   host.present(<construction>, animated: false)
    // },
  ]
}
