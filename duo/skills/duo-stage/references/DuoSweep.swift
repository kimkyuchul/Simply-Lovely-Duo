//  DuoSweep.swift
//
//  Shows one screen at a time in a window that belongs to the app's own scene and records
//  what the system says about each. Dead code unless the app is launched with DUO_SWEEP=1.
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
//  It does not pose the device and it does not launch again for each pose. It stays up and
//  shoots whenever the pose it is in changes, which is what a person does: open the app, then
//  fold it. A layout that survives a cold launch in landscape can still break on the way
//  there, and a run that relaunches per pose never sees that.
//
//  Posing is left outside for two reasons. Folding is physical state an app cannot set. And
//  asking to rotate is resolved against what the app declares it supports, which is the thing
//  being measured, so the request is refused in exactly the apps worth measuring.
//
//  Nothing here navigates. Each screen is constructed directly, so no login, no tab taps, and
//  no data loading stand between the sweep and a screen buried deep in the app.
//
//  `Task` is written as `_Concurrency.Task` throughout. Plenty of apps have a type of their
//  own by that name, and in those the short spelling resolves to theirs and does not build.

import SwiftUI
import UIKit

/// The sweep's window outlives every pass, so something has to hold it. A local would
/// deallocate it and the scene would drop back to the app's own window.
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

  /// The one line the host app adds. Safe to leave in: without the variable it returns
  /// before touching anything.
  nonisolated static func startIfRequested() {
    guard ProcessInfo.processInfo.environment["DUO_SWEEP"] == "1" else { return }
    _Concurrency.Task { @MainActor in
      let dir = FileManager.default.urls(for: .documentDirectory, in: .userDomainMask)[0]
      await watch(writingInto: dir)
    }
  }

  /// Whether the system is currently dividing this window around the fold.
  ///
  /// The region is described as conditional on how the device is being held, so an open device
  /// and a part-way one are the same size and not the same layout.
  static func foldedRegions(_ window: UIWindow) -> [CGRect] {
    guard #available(iOS 27.1, *) else { return [] }
    return window.reservedRegions(kind: .division, options: [.includeInactive])
      .filter(\.isActive)
      .map(\.frame)
  }

  /// Which edge the standard vertical bar stands on, when one stands at all. Turning the device
  /// the other way puts it on the other edge, and that edge is what a layout collides with, so
  /// it is the part of the pose worth naming rather than the direction anyone asked for.
  static func barEdgeName(_ window: UIWindow) -> String {
    guard #available(iOS 27.1, *) else { return "" }
    switch window.traitCollection.verticalBarEdge.rawValue {
    case 1: return "-leading"
    case 2: return "-trailing"
    default: return ""
    }
  }

  /// Named from the window. Nothing here is told how the device is being held, which is the
  /// point: a label taken from a request would be wrong on every run the device ignored.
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
  ///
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
      try? await _Concurrency.Task.sleep(for: .milliseconds(200))
    }
    if let scene = scenes().first(where: { $0.activationState == .foregroundActive }) {
      return (scene, "foreground scene, no key window")
    }
    return nil
  }

  /// How many views the screen actually produced. A screen that stood up but drew nothing
  /// cannot overflow anything, so a verdict read off its image would be a false pass. No
  /// threshold here: what counts as empty differs per app, so the number is reported and
  /// the reader judges it.
  static func viewCount(_ view: UIView) -> Int {
    1 + view.subviews.reduce(0) { $0 + viewCount($1) }
  }

  /// Stays up for the whole session. Each time the pose changes it shoots every screen again
  /// and writes that pose's own report, so nothing a later pose does can overwrite an earlier
  /// one and the runner can wait on a file named after the pose it just set.
  ///
  /// Polled rather than driven by a trait callback: a fold and a rotation arrive by different
  /// paths, and a poll catches both without this file having to know which is which.
  static func watch(writingInto directory: URL) async {
    guard !screens.isEmpty else {
      append("no screens listed", to: "sweep.txt", in: directory)
      return
    }
    guard let (scene, how) = await liveScene() else {
      append("no live window scene", to: "sweep.txt", in: directory)
      return
    }
    append("watching. scene found by \(how)", to: "sweep.txt", in: directory)

    // One window for the whole session; only its root view controller changes. A window per
    // screen would churn the scene for no gain.
    let window = UIWindow(windowScene: scene)
    window.makeKeyAndVisible()

    var shot: Set<String> = []
    while true {
      let pose = poseName(for: window)
      if !shot.contains(pose) {
        shot.insert(pose)
        await shootEveryScreen(in: window, pose: pose, directory: directory)
      }
      try? await _Concurrency.Task.sleep(for: .milliseconds(400))
    }
  }

  private static func append(_ line: String, to name: String, in directory: URL) {
    let url = directory.appendingPathComponent(name)
    let existing = (try? String(contentsOf: url, encoding: .utf8)).map { $0 + "\n" } ?? ""
    try? (existing + line).write(to: url, atomically: true, encoding: .utf8)
  }

  private static func shootEveryScreen(in window: UIWindow, pose: String, directory: URL) async {
    let file = "sweep-\(pose).txt"
    func note(_ line: String) { append(line, to: file, in: directory) }
    var shots = 0

    for screen in screens {
      let root = screen.make()
      window.rootViewController = root
      window.layoutIfNeeded()

      // Reading immediately answers "unspecified" and reports no regions: the system has not
      // finished placing the window yet. Give it runloop turns before believing anything.
      try? await _Concurrency.Task.sleep(for: .milliseconds(700))

      // Presented without animation, which still needs a turn of the runloop to settle, and
      // a sheet needs more than a push: it resolves a detent against the window it landed in.
      if let over = screen.over {
        over(root)
        try? await _Concurrency.Task.sleep(for: .milliseconds(900))
      }

      let size = window.bounds.size
      let inset = window.safeAreaInsets
      let views = window.rootViewController.map { viewCount($0.view) } ?? 0
      // The root's own type, not a guess at what kind of thing it is. A screen that was meant
      // to stand inside a container and went in alone shows up here as the leaf, and the
      // picture is then missing whatever the container draws. No class is looked for by name:
      // an app's bar need not be a system type, and the ways of hiding one cannot be listed.
      let rootType = window.rootViewController.map { String(describing: type(of: $0)) } ?? "none"
      note("[\(pose)] \(screen.name) root=\(rootType) window=\(Int(size.width))x\(Int(size.height)) views=\(views)")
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
        try? await _Concurrency.Task.sleep(for: .milliseconds(200))
      }
    }

    // Written last, so a runner waiting on this line never reads a half-finished pose.
    note("done: \(shots) images from \(screens.count) screens")
  }
}
