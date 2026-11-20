//  DuoSweep.swift
//
//  Shows one screen at a time in a window that belongs to the app's own scene, rotates the
//  scene itself, and records what the system says about each. Dead code unless the app is
//  launched with DUO_SWEEP=1.
//
//  Copy this file into the app target's sources unchanged. The screens to shoot go in a
//  separate file, DuoScreens.swift, so that adding them never touches this one. Then call
//  `DuoSweep.startIfRequested()` once from wherever the app starts.
//
//  The window is the whole trick. `UIWindow(windowScene:)` joins the running scene, so the
//  system treats its contents as app UI: it stands the toolbar up on the Duo's outer display
//  and reports the hinge as a reserved region. A window made with `UIWindow(frame:)` belongs
//  to no scene and gets neither, which is why a plain snapshot never shows a bar.
//
//  One launch covers every orientation, because the scene can rotate itself. It cannot fold
//  itself: that is physical device state, so the fold happens outside and this runs again.
//
//  Nothing here navigates. Each screen is constructed directly, so no login, no tab taps, and
//  no data loading stand between the sweep and a screen buried deep in the app.

import SwiftUI
import UIKit

/// The sweep's window outlives `run`, so something has to hold it. A local would deallocate
/// it mid-sweep and the scene would drop back to the app's own window.
@MainActor private var sweepWindow: UIWindow?

@MainActor
enum DuoSweep {
  /// A controller rather than a view, so UIKit screens go in directly and SwiftUI screens
  /// wrap themselves. A view-typed entry would make every UIKit app wrap twice for nothing.
  ///
  /// `over` presents something on the screen once it is standing. What a sheet looks like is
  /// decided by the window it is in and the thing behind it, so presenting it is the only way
  /// to see the height it takes and what it leaves visible.
  struct Screen {
    let name: String
    let make: @MainActor () -> UIViewController
    var over: (@MainActor (UIViewController) -> Void)?

    init(
      name: String,
      make: @escaping @MainActor () -> UIViewController,
      over: (@MainActor (UIViewController) -> Void)? = nil
    ) {
      self.name = name
      self.make = make
      self.over = over
    }
  }

  /// Upside-down portrait is left out because the device refuses it. Both landscapes are in,
  /// because on this device they are not mirror images of each other: the vertical bar sits on
  /// the opposite edge, which is the thing a layout runs into.
  enum Orientation: CaseIterable {
    case portrait, landscapeLeft, landscapeRight

    var name: String {
      switch self {
      case .portrait: "portrait"
      case .landscapeLeft: "landscape-left"
      case .landscapeRight: "landscape-right"
      }
    }

    var mask: UIInterfaceOrientationMask {
      switch self {
      case .portrait: .portrait
      case .landscapeLeft: .landscapeLeft
      case .landscapeRight: .landscapeRight
      }
    }

    var wantsWide: Bool { self != .portrait }
  }

  /// The one line the host app adds. Safe to leave in: without the variable it returns
  /// before touching anything.
  nonisolated static func startIfRequested() {
    guard ProcessInfo.processInfo.environment["DUO_SWEEP"] == "1" else { return }
    Task { @MainActor in
      let dir = FileManager.default.urls(for: .documentDirectory, in: .userDomainMask)[0]
      sweepWindow = await run(into: dir)
    }
  }

  /// Whether the system is currently dividing this window around the fold.
  ///
  /// The region is described as conditional on how the device is being held, so an open device
  /// and a part-way one are the same size and not the same layout. Read rather than assumed:
  /// nothing here is told which way the device was folded.
  static func foldedRegions(_ window: UIWindow) -> [CGRect] {
    guard #available(iOS 27.1, *) else { return [] }
    return window.reservedRegions(kind: .division, options: [.includeInactive])
      .filter(\.isActive)
      .map(\.frame)
  }

  /// Which edge the standard vertical bar stands on, when one stands at all. Turning the device
  /// the other way puts it on the other edge, and that edge is what a layout collides with, so
  /// it is the part of the pose worth naming rather than the direction that was requested.
  static func barEdgeName(_ window: UIWindow) -> String {
    guard #available(iOS 27.1, *) else { return "" }
    switch window.traitCollection.verticalBarEdge.rawValue {
    case 1: return "-leading"
    case 2: return "-trailing"
    default: return ""
    }
  }

  /// Named from the window, not from a pose we asked for. The device decides which display is
  /// live and how big the window is; guessing would put the wrong label on the evidence.
  ///
  /// Poses share a display and a size and differ only by the fold or by which way round the
  /// device is, so the name carries both. Without them they write to one filename and each
  /// overwrites the last.
  static func poseName(for window: UIWindow) -> String {
    let size = window.bounds.size
    let wide = size.width > size.height
    let inner = max(size.width, size.height) > 800
    let divided = foldedRegions(window).isEmpty ? "" : "-folded"
    return "\(inner ? "inner" : "outer")-\(wide ? "landscape" : "portrait")\(divided)\(barEdgeName(window))"
  }

  /// A scene can be live on either display, and a Duo has two. The scene behind the key
  /// window is the one being looked at; `.first` would sometimes pick the dark one.
  ///
  /// Polls because the entry point that calls `startIfRequested` may run before the scene
  /// attaches, and that entry point differs from app to app.
  /// Falls back to a foreground-active scene because a window outside this process can hold
  /// the key, and then none of this app's windows claim it. Waiting for a key window that
  /// another process owns would time out with a live scene sitting right there.
  static func liveScene(waitingUpTo seconds: Double = 10) async -> (scene: UIWindowScene, how: String)? {
    func scenes() -> [UIWindowScene] {
      UIApplication.shared.connectedScenes.compactMap { $0 as? UIWindowScene }
    }
    for _ in 0 ..< Int(seconds * 5) {
      if let scene = scenes().flatMap(\.windows).first(where: { $0.isKeyWindow })?.windowScene {
        return (scene, "key window")
      }
      try? await Task.sleep(for: .milliseconds(200))
    }
    if let scene = scenes().first(where: { $0.activationState == .foregroundActive }) {
      return (scene, "foreground scene, no key window")
    }
    return nil
  }

  /// Rotating is a request, not a command: the system resolves it against what the app supports
  /// and says nothing when it declines. The return value is read off the window afterwards
  /// rather than taken from the call.
  ///
  /// It can only tell that the window turned, not which way round it ended up: both landscapes
  /// are wide. Which way round it actually went is in the pose name, from the edge the bar
  /// stands on, and two runs that land on the same edge collide there instead of here.
  static func rotate(to orientation: Orientation, scene: UIWindowScene, window: UIWindow) async -> Bool {
    scene.requestGeometryUpdate(.iOS(interfaceOrientations: orientation.mask))
    try? await Task.sleep(for: .milliseconds(1200))
    window.layoutIfNeeded()
    let size = window.bounds.size
    return (size.width > size.height) == orientation.wantsWide
  }

  /// How many views the screen actually produced. A screen that stood up but drew nothing
  /// cannot overflow anything, so a verdict read off its image would be a false pass. No
  /// threshold here: what counts as empty differs per app, so the number is reported and
  /// the reader judges it.
  static func viewCount(_ view: UIView) -> Int {
    1 + view.subviews.reduce(0) { $0 + viewCount($1) }
  }

  static func run(into directory: URL) async -> UIWindow? {
    var report: [String] = []
    func note(_ line: String) {
      report.append(line)
      try? report.joined(separator: "\n").write(
        to: directory.appendingPathComponent("sweep.txt"), atomically: true, encoding: .utf8
      )
    }

    guard !screens.isEmpty else {
      note("no screens listed")
      return nil
    }
    guard let (scene, how) = await liveScene() else {
      note("no live window scene")
      return nil
    }
    note("scene found by \(how)")

    // One window for the whole sweep; only its root view controller changes. A window per
    // screen would churn the scene for no gain.
    let window = UIWindow(windowScene: scene)
    window.makeKeyAndVisible()

    var shots = 0
    for orientation in Orientation.allCases {
      guard await rotate(to: orientation, scene: scene, window: window) else {
        note("skipped \(orientation.name): the window did not turn that way")
        continue
      }

      for screen in screens {
        let root = screen.make()
        window.rootViewController = root
        window.layoutIfNeeded()

        // Reading immediately answers "unspecified" and reports no regions: the system has not
        // finished placing the window yet. Give it runloop turns before believing anything.
        try? await Task.sleep(for: .milliseconds(700))

        // Presented without animation, which still needs a turn of the runloop to settle, and
        // a sheet needs more than a push: it resolves a detent against the window it landed in.
        if let over = screen.over {
          over(root)
          try? await Task.sleep(for: .milliseconds(900))
        }

        let size = window.bounds.size
        let pose = poseName(for: window)
        let inset = window.safeAreaInsets
        let views = window.rootViewController.map { viewCount($0.view) } ?? 0
        note("[\(pose)] \(screen.name) window=\(Int(size.width))x\(Int(size.height)) views=\(views)")
        note("  safeArea t=\(inset.top) l=\(inset.left) b=\(inset.bottom) r=\(inset.right)")

        // Whatever sits over the screen is in the image too, so the reader has to know it is
        // there before reading a layout off the picture. Its own view count is reported
        // separately, because a sheet that resolved to nothing looks the same in a thumbnail
        // as one the window had no room for.
        if let presented = root.presentedViewController {
          note("  over it \(type(of: presented)) views=\(viewCount(presented.view))")
        }

        if #available(iOS 27.1, *) {
          let edge = window.traitCollection.verticalBarEdge
          let division = window.reservedRegions(kind: .division, options: [.includeInactive])
          let occlusion = window.reservedRegions(kind: .occlusion, options: [.includeInactive])
          note("  verticalBarEdge=\(edge.rawValue) division=\(division.count) occlusion=\(occlusion.count)")
          for region in division where region.isActive {
            note("  division \(region.frame)")
          }
          for region in occlusion where region.isActive {
            note("  occlusion \(region.frame)")
          }
        }

        // The window is on a real scene, so the compositor has something to draw. This is the
        // call that returned a blank page for a detached window.
        let renderer = UIGraphicsImageRenderer(bounds: window.bounds)
        let image = renderer.image { _ in
          window.drawHierarchy(in: window.bounds, afterScreenUpdates: true)
        }
        let url = directory.appendingPathComponent("\(pose)-\(screen.name).png")
        if let data = image.pngData(), (try? data.write(to: url)) != nil {
          shots += 1
          note("  wrote \(url.lastPathComponent)")
        } else {
          note("  could not write \(url.lastPathComponent)")
        }

        // Taken down before the next root goes in. Swapping the root out from under a live
        // presentation leaves the transition half finished, and the next screen inherits it.
        if root.presentedViewController != nil {
          root.dismiss(animated: false)
          try? await Task.sleep(for: .milliseconds(200))
        }
      }
    }

    note("done: \(shots) images from \(screens.count) screens")
    return window
  }
}
