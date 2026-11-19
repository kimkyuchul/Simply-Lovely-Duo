//
//  ContentView.swift
//  Cotejo
//
//  Created by Kyuchul Kim.
//

import SwiftUI
import UIKit

// MARK: - OverflowDemo

/// A screen shaped like the ones that break on a folded Duo: a vertical stack of fixed
/// heights with no scroll container. The minimum it can occupy is 130 + 87 + 12*3 + 56*4
/// = 477pt, which is more than the 466pt the outer display gives in landscape, so the last
/// control cannot be reached there.
struct OverflowDemo: View {
  var body: some View {
    VStack(spacing: 0) {
      Spacer(minLength: 130)

      VStack(spacing: 12) {
        RoundedRectangle(cornerRadius: 6)
          .fill(.black.opacity(0.85))
          .frame(width: 234, height: 56)
        Text("로그인 화면 모양만 흉내낸 것")
          .font(.system(size: 16))
          .foregroundStyle(.secondary)
      }

      Spacer()

      VStack(spacing: 0) {
        button("애플로 로그인", .black).padding(.top, 87)
        button("카카오로 로그인", Color(red: 0.98, green: 0.88, blue: 0.0)).padding(.top, 12)
        button("네이버로 로그인", Color(red: 0.03, green: 0.78, blue: 0.35)).padding(.top, 12)
        button("구글로 로그인", Color(red: 0.26, green: 0.52, blue: 0.96)).padding(.top, 12)
      }

      Spacer()
    }
    .frame(maxWidth: .infinity, maxHeight: .infinity)
    .background(.white)
  }

  private func button(_ title: String, _ fill: Color) -> some View {
    Text(title)
      .font(.system(size: 16, weight: .semibold))
      .foregroundStyle(fill == .black ? .white : .black)
      .frame(maxWidth: .infinity)
      .frame(height: 56)
      .background(fill, in: RoundedRectangle(cornerRadius: 8))
      .padding(.horizontal, 24)
  }
}

// MARK: - ContentView

struct ContentView: View {
  var body: some View {
    OverflowDemo()
  }
}

// MARK: - PoseSnapshot

/// Renders a view at the four Duo poses without a Duo.
///
/// This is what a snapshot test does: host the view in a window of a chosen size, hand it
/// the safe-area insets by hand, and read the pixels. Nothing here asks the device what it
/// is, which is why it runs anywhere — and why the system's own vertical bar and the hinge's
/// reserved regions never appear.
enum PoseSnapshot {
  struct Pose {
    let name: String
    let size: CGSize
    /// Supplied, not measured. On a real Duo these come from the window.
    let safeArea: UIEdgeInsets
    let horizontal: UIUserInterfaceSizeClass
    let vertical: UIUserInterfaceSizeClass
  }

  static let poses: [Pose] = [
    Pose(
      name: "outer-portrait",
      size: CGSize(width: 466, height: 678),
      safeArea: UIEdgeInsets(top: 59, left: 0, bottom: 34, right: 0),
      horizontal: .compact,
      vertical: .regular
    ),
    Pose(
      name: "outer-landscape",
      size: CGSize(width: 678, height: 466),
      safeArea: UIEdgeInsets(top: 0, left: 59, bottom: 21, right: 84),
      horizontal: .compact,
      vertical: .compact
    ),
    Pose(
      name: "inner-portrait",
      size: CGSize(width: 669, height: 951),
      safeArea: UIEdgeInsets(top: 59, left: 0, bottom: 34, right: 0),
      horizontal: .regular,
      vertical: .regular
    ),
    Pose(
      name: "inner-landscape",
      size: CGSize(width: 951, height: 669),
      safeArea: UIEdgeInsets(top: 0, left: 59, bottom: 21, right: 84),
      horizontal: .regular,
      vertical: .regular
    ),
  ]

  @MainActor
  static func writeAll(_ view: some View, to directory: URL) -> [String] {
    var written: [String] = []
    for pose in poses {
      let host = UIHostingController(rootView: view)
      host.additionalSafeAreaInsets = pose.safeArea
      host.overrideUserInterfaceStyle = .light
      host.setOverrideTraitCollection(
        UITraitCollection { mutable in
          mutable.horizontalSizeClass = pose.horizontal
          mutable.verticalSizeClass = pose.vertical
        },
        forChild: host
      )

      let window = UIWindow(frame: CGRect(origin: .zero, size: pose.size))
      window.rootViewController = host
      window.isHidden = false
      window.layoutIfNeeded()

      // `drawHierarchy(afterScreenUpdates:)` needs a window the system actually composites;
      // one created here is attached to no scene, so it draws nothing but white. Rendering
      // the layer tree works offscreen, which is what a window like this is.
      let renderer = UIGraphicsImageRenderer(size: pose.size)
      let image = renderer.image { context in
        window.layer.render(in: context.cgContext)
      }

      // What a snapshot cannot know. Printed so the gap is visible, not assumed.
      var duo = "reservedRegions=n/a verticalBarEdge=n/a (SDK < 27.1)"
      if #available(iOS 27.1, *) {
        duo = "reservedRegions=\(host.view.reservedRegions(kind: .division).count) "
          + "verticalBarEdge=\(host.traitCollection.verticalBarEdge.rawValue)"
      }
      print("[pose] \(pose.name) size=\(Int(pose.size.width))x\(Int(pose.size.height)) \(duo)")

      let url = directory.appendingPathComponent("\(pose.name).png")
      if let data = image.pngData(), (try? data.write(to: url)) != nil {
        written.append(url.lastPathComponent)
      }
    }
    return written
  }
}

// MARK: - Demo screens

/// A tabbed screen. The bar is what the system relocates on a Duo, so a sweep that never
/// shows one proves nothing about bars.
struct TabbedDemo: View {
  var body: some View {
    TabView {
      Tab("홈", systemImage: "house.fill") { OverflowDemo() }
      Tab("내역", systemImage: "list.bullet") { Color.orange.opacity(0.2) }
      Tab("더보기", systemImage: "ellipsis") { Color.green.opacity(0.2) }
    }
  }
}

/// The same content inside a scroll container — the smallest fix for the overflow, kept here
/// so a sweep shows the before and the after side by side.
struct ScrollingDemo: View {
  var body: some View {
    GeometryReader { proxy in
      ScrollView {
        OverflowDemo().frame(minHeight: proxy.size.height)
      }
    }
  }
}

// MARK: - ScreenSweep

/// Shows one screen at a time in a window that belongs to the app's own scene, and records
/// what the system says about each.
///
/// The window is the whole trick. `UIWindow(windowScene:)` joins the running scene, so the
/// system treats its contents as app UI: it stands the toolbar up on the Duo's outer display
/// and reports the hinge as a reserved region. A window made with `UIWindow(frame:)` belongs
/// to no scene and gets neither, which is why a plain snapshot never shows a bar.
///
/// Nothing here navigates. Each screen is constructed directly, so no login, no tab taps, and
/// no data loading stand between the sweep and a screen buried deep in the app.
enum ScreenSweep {
  struct Screen {
    let name: String
    let make: @MainActor () -> AnyView
  }

  static let screens: [Screen] = [
    Screen(name: "login") { AnyView(OverflowDemo()) },
    Screen(name: "tabbed") { AnyView(TabbedDemo()) },
    Screen(name: "scrolling") { AnyView(ScrollingDemo()) },
  ]

  /// Named from the window, not from a pose we asked for. The device decides which display is
  /// live and how big the window is; guessing would put the wrong label on the evidence.
  static func poseName(for size: CGSize) -> String {
    let wide = size.width > size.height
    let inner = max(size.width, size.height) > 800
    return "\(inner ? "inner" : "outer")-\(wide ? "landscape" : "portrait")"
  }

  /// A scene can be live on either display, and a Duo has two. The scene behind the key
  /// window is the one being looked at; `.first` would sometimes pick the dark one.
  @MainActor
  static func liveScene() -> UIWindowScene? {
    UIApplication.shared.connectedScenes
      .compactMap { $0 as? UIWindowScene }
      .flatMap(\.windows)
      .first { $0.isKeyWindow }?
      .windowScene
  }

  @MainActor
  static func run(into directory: URL) async -> UIWindow? {
    var report: [String] = []
    func note(_ line: String) {
      report.append(line)
      try? report.joined(separator: "\n").write(
        to: directory.appendingPathComponent("sweep.txt"), atomically: true, encoding: .utf8
      )
    }

    guard let scene = liveScene() else {
      note("no live window scene")
      return nil
    }

    // One window for the whole sweep; only its root view controller changes. A window per
    // screen would churn the scene for no gain.
    let window = UIWindow(windowScene: scene)
    window.makeKeyAndVisible()

    for screen in screens {
      window.rootViewController = UIHostingController(rootView: screen.make())
      window.layoutIfNeeded()

      // Reading immediately answers "unspecified" and reports no regions: the system has not
      // finished placing the window yet. Give it runloop turns before believing anything.
      try? await Task.sleep(for: .milliseconds(700))

      let size = window.bounds.size
      let pose = poseName(for: size)
      let inset = window.safeAreaInsets
      note("[\(pose)] \(screen.name) window=\(Int(size.width))x\(Int(size.height))")
      note("  safeArea t=\(inset.top) l=\(inset.left) b=\(inset.bottom) r=\(inset.right)")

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
        note("  wrote \(url.lastPathComponent)")
      } else {
        note("  could not write \(url.lastPathComponent)")
      }
    }

    note("done: \(screens.count) screens")
    return window
  }
}
