//
//  Identity.swift
//  Cotejo
//
//  Created by Kyuchul Kim on 2026-10-01.
//

import CotejoModel
import Darwin
import Foundation

/// What the app says about itself when a connection opens.
///
/// The app speaks first because it is the side that knows this. The Mac learns which app
/// it reached only when this arrives.
///
/// Nothing here asks the host app for anything. Every value is read from the bundle or
/// the environment, because an SDK that needs a configuration step is one more thing to
/// get wrong in someone else's project.
enum Identity {
  static let sdkVersion = "0.1.0"

  static func hello() -> Hello {
    let info = Bundle.main.infoDictionary ?? [:]
    let environment = ProcessInfo.processInfo.environment

    return Hello(
      // A test bundle has no identifier, and an empty one is refused by the handshake.
      appBundleID: Bundle.main.bundleIdentifier
        ?? environment["COTEJO_APP_BUNDLE_ID"]
        ?? "",
      appName: info["CFBundleDisplayName"] as? String
        ?? info["CFBundleName"] as? String
        ?? ProcessInfo.processInfo.processName,
      appVersion: info["CFBundleShortVersionString"] as? String ?? "",
      deviceName: deviceName(environment),
      osVersion: ProcessInfo.processInfo.operatingSystemVersionString,
      sdkVersion: sdkVersion,
      appIcon: appIcon(info),
      // Simulators share the Mac's loopback, so without this they would all look like
      // the same device.
      simulatorID: environment["SIMULATOR_UDID"]
    )
  }

  /// The device as it calls itself.
  ///
  /// iOS does not hand an unentitled app the name a person gave their phone, so this is
  /// the model. On a real device the Mac asks lockdownd for the better name and falls
  /// back to this.
  private static func deviceName(_ environment: [String: String]) -> String {
    if let simulator = environment["SIMULATOR_DEVICE_NAME"] { return simulator }
    var system = utsname()
    guard uname(&system) == 0 else { return "Unknown device" }
    return withUnsafeBytes(of: &system.machine) { bytes in
      String(cString: bytes.baseAddress!.assumingMemoryBound(to: CChar.self))
    }
  }

  /// The icon the app already ships, read straight out of the bundle.
  ///
  /// Asking the host app to hand over an asset it has already shipped would be a setup
  /// step that buys nothing. The last entry is the largest the bundle carries.
  private static func appIcon(_ info: [String: Any]) -> Data? {
    guard
      let icons = info["CFBundleIcons"] as? [String: Any],
      let primary = icons["CFBundlePrimaryIcon"] as? [String: Any],
      let files = primary["CFBundleIconFiles"] as? [String],
      let name = files.last
    else { return nil }

    // The compiled icon sits at the bundle root under a scale suffix.
    for candidate in ["\(name)@3x", "\(name)@2x", name] {
      if let url = Bundle.main.url(forResource: candidate, withExtension: "png"),
         let data = try? Data(contentsOf: url)
      {
        return data
      }
    }
    return nil
  }
}
