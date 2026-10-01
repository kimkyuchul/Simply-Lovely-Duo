//
//  ContentView.swift
//  Cotejo
//
//  Created by Kyuchul Kim on 2026-10-01.
//

import SwiftUI

#if DEBUG
  import CotejoKit
#endif

/// Says whether the SDK is listening, so a person can tell a connection problem from a
/// build that never started one.
struct ContentView: View {
  var body: some View {
    VStack(spacing: 12) {
      Image(systemName: status == nil ? "app.dashed" : "dot.radiowaves.left.and.right")
        .font(.system(size: 44))
        .foregroundStyle(status == nil ? Color.secondary : Color.green)
      Text(status ?? "SDK가 실행되지 않았습니다")
        .font(.callout)
        .foregroundStyle(.secondary)
    }
  }

  private var status: String? {
    #if DEBUG
      guard let port = Cotejo.port else { return nil }
      return "127.0.0.1:\(port) 에서 대기 중"
    #else
      return nil
    #endif
  }
}

#Preview {
  ContentView()
}
