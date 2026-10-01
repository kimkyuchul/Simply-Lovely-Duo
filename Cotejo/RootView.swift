//
//  RootView.swift
//  Cotejo
//
//  Created by Kyuchul Kim on 2026-10-01.
//

import CotejoHostService
import CotejoModel
import SwiftUI

/// The window. A sidebar of connected apps and a detail pane for the selected one.
///
/// There is no app picker and no "connect" button. The unit of discovery is an app that
/// turned a listener on, so an app appears here by connecting and nowhere else.
struct RootView: View {
  let store: ConnectionStore

  @State private var selection: Connection.ID?

  var body: some View {
    NavigationSplitView {
      sidebar
    } detail: {
      detail
    }
  }

  private var sidebar: some View {
    List(store.connections, selection: $selection) { connection in
      ConnectionRow(hello: connection.hello)
        .tag(connection.id)
    }
    .navigationTitle("Cotejo")
    .overlay {
      if store.connections.isEmpty {
        ContentUnavailableView(
          "앱을 기다리는 중",
          systemImage: "app.dashed",
          description: Text("SDK를 심은 앱을 실행하면 여기에 나타납니다.")
        )
      }
    }
  }

  @ViewBuilder private var detail: some View {
    if let connection = store.connections.first(where: { $0.id == selection }) {
      ConnectionDetailView(hello: connection.hello)
    } else {
      ContentUnavailableView("연결된 앱이 없습니다", systemImage: "rectangle.on.rectangle.slash")
    }
  }
}

// MARK: - ConnectionRow

private struct ConnectionRow: View {
  let hello: Hello

  var body: some View {
    HStack(spacing: 8) {
      AppIcon(data: hello.appIcon)
        .frame(width: 20, height: 20)
      VStack(alignment: .leading, spacing: 1) {
        Text(hello.appName)
        Text(hello.deviceName)
          .font(.caption)
          .foregroundStyle(.secondary)
      }
    }
  }
}

#Preview("비어 있음") {
  RootView(store: ConnectionStore())
}
