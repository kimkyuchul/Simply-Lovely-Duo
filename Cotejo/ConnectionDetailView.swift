//
//  ConnectionDetailView.swift
//  Cotejo
//
//  Created by Kyuchul Kim on 2026-10-01.
//

import AppKit
import CotejoHostService
import CotejoModel
import SwiftUI

/// What the app said about itself in its hello, and nothing more.
///
/// The view reads the wire values as they arrived. It does not reach for a device or a
/// bundle of its own, because the host is not the side that knows them.
struct ConnectionDetailView: View {
  let connection: Connection

  private var hello: Hello { connection.hello }

  var body: some View {
    Form {
      Section {
        LabeledContent("앱", value: hello.appName)
        LabeledContent("번들 ID", value: hello.appBundleID)
        LabeledContent("앱 버전", value: display(hello.appVersion))
      }
      Section {
        LabeledContent("기기", value: hello.deviceName)
        LabeledContent("OS", value: display(hello.osVersion))
        LabeledContent("시뮬레이터 ID", value: display(hello.simulatorID))
      }
      Section {
        LabeledContent("SDK 버전", value: display(hello.sdkVersion))
        LabeledContent("프로토콜", value: String(hello.protocolVersion))
      }
      Section("이 앱이 답하는 이름") {
        if connection.names.isEmpty {
          Text("없음")
            .foregroundStyle(.secondary)
        } else {
          ForEach(connection.names, id: \.self) { name in
            Text(name)
              .font(.system(.body, design: .monospaced))
          }
        }
      }
    }
    .formStyle(.grouped)
    .navigationTitle(hello.appName)
    .navigationSubtitle(hello.appBundleID)
    .toolbar {
      AppIcon(data: hello.appIcon)
        .frame(width: 18, height: 18)
    }
  }

  /// An empty wire string is a value the app did not report, not a value that is blank.
  private func display(_ value: String?) -> String {
    guard let value, !value.isEmpty else { return "알 수 없음" }
    return value
  }
}

// MARK: - AppIcon

/// The PNG the SDK read out of the app bundle, or a placeholder when there was none.
struct AppIcon: View {
  let data: Data?

  var body: some View {
    if let data, let image = NSImage(data: data) {
      Image(nsImage: image)
        .resizable()
        .clipShape(.rect(cornerRadius: 4))
    } else {
      Image(systemName: "app.dashed")
        .resizable()
        .foregroundStyle(.secondary)
    }
  }
}

#Preview {
  ConnectionDetailView(
    connection: Connection(
      hello: Hello(
        appBundleID: "com.example.demo",
        appName: "Demo",
        appVersion: "1.0",
        deviceName: "iPhone 17 Pro",
        osVersion: "26.0",
        sdkVersion: "0.1.0",
        simulatorID: "8A1F0C2E-0000-4000-8000-000000000000"
      ),
      names: ["screen.dump"]
    )
  )
}
