//
//  Handshake.swift
//  Cotejo
//
//  Created by Kyuchul Kim on 2026-10-01.
//

import Foundation

/// The first message on a new connection, sent by the app.
///
/// The app speaks first because it is the side that knows its own identity. The Mac
/// only learns which app it reached once this arrives.
public struct Hello: Hashable, Sendable, Codable {
  public let protocolVersion: Int
  public let appBundleID: String
  public let appName: String
  public let appVersion: String
  public let deviceName: String
  /// As the device reports it, so two identically named devices can be told apart.
  public let osVersion: String
  public let sdkVersion: String
  /// PNG read from the app bundle, so an app never hands Cotejo an asset it already ships.
  public let appIcon: Data?
  /// The simulator's UDID when the app runs in one. Simulators share the Mac's loopback,
  /// so without this every simulator would be the same device.
  public let simulatorID: String?

  public init(
    protocolVersion: Int = CotejoProtocol.version,
    appBundleID: String,
    appName: String,
    appVersion: String = "",
    deviceName: String,
    osVersion: String = "",
    sdkVersion: String,
    appIcon: Data? = nil,
    simulatorID: String? = nil
  ) {
    self.protocolVersion = protocolVersion
    self.appBundleID = appBundleID
    self.appName = appName
    self.appVersion = appVersion
    self.deviceName = deviceName
    self.osVersion = osVersion
    self.sdkVersion = sdkVersion
    self.appIcon = appIcon
    self.simulatorID = simulatorID
  }
}

/// The Mac's answer to a hello.
public struct Ack: Hashable, Sendable, Codable {
  public enum Rejection: String, Sendable, Codable {
    case unsupportedProtocolVersion
    case missingAppIdentity
  }

  public let accepted: Bool
  public let rejection: Rejection?
  public let hostProtocolVersion: Int

  public init(accepted: Bool, rejection: Rejection? = nil) {
    self.accepted = accepted
    self.rejection = rejection
    hostProtocolVersion = CotejoProtocol.version
  }

  /// Decides whether a hello can start a session.
  public static func evaluate(_ hello: Hello) -> Ack {
    guard CotejoProtocol.isSupported(version: hello.protocolVersion) else {
      return Ack(accepted: false, rejection: .unsupportedProtocolVersion)
    }
    guard !hello.appBundleID.isEmpty else {
      return Ack(accepted: false, rejection: .missingAppIdentity)
    }
    return Ack(accepted: true)
  }
}
