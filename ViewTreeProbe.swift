//
//  ViewTreeProbe.swift
//  PayWatchKoreaiOS
//
//  Created by 김규철 on 10/1/26.
//  Copyright © 2026 biz.emmaus.paywatch. All rights reserved.
//

import UIKit

#if DEBUG
    /// SwiftUI 렌더 트리에서 텍스트/폰트/색이 어디까지 뽑히는지 확인하는 일회성 프로브
    enum ViewTreeProbe {
        static func dump() {
            guard let window = UIApplication.shared.connectedScenes
                .compactMap({ $0 as? UIWindowScene })
                .flatMap(\.windows)
                .first(where: \.isKeyWindow)
            else {
                print("[Probe] key window 없음")
                return
            }

            print("[Probe] ===== start =====")
            walk(window, depth: 0)
            print("[Probe] ===== end =====")
        }

        private static func walk(_ view: UIView, depth: Int) {
            let pad = String(repeating: "  ", count: depth)
            let name = String(describing: type(of: view))
            let frame = view.frame.integral

            var found: [String] = []

            // 1. UILabel 경로 (UIKit 또는 SwiftUI가 UILabel을 쓰는 경우)
            if let label = view as? UILabel {
                found.append("text=\"\(label.text ?? "")\"")
                found.append("font=\(label.font?.fontName ?? "nil")/\(label.font?.pointSize ?? 0)")
                found.append("color=\(hex(label.textColor))")
            }

            // 2. 접근성 라벨 경로 (SwiftUI Text가 대체로 여기에 올라온다)
            if let axLabel = view.accessibilityLabel, !axLabel.isEmpty {
                found.append("ax=\"\(axLabel)\"")
            }

            // 3. 폰트를 들고 있을 가능성이 있는 private 프로퍼티 탐색
            for key in ["font", "_font", "textFont", "attributedText", "text"] {
                guard view.responds(to: NSSelectorFromString(key)) else { continue }
                guard let value = view.value(forKey: key) else { continue }
                found.append("\(key)→\(describe(value))")
            }

            if found.isEmpty {
                print("\(pad)\(name) \(frame)")
            } else {
                print("\(pad)\(name) \(frame) | \(found.joined(separator: " "))")
            }

            for subview in view.subviews {
                walk(subview, depth: depth + 1)
            }
        }

        private static func describe(_ value: Any) -> String {
            switch value {
            case let font as UIFont: "\(font.fontName)/\(font.pointSize)"
            case let text as NSAttributedString: "attr(\"\(text.string)\")"
            case let text as String: "\"\(text)\""
            default: String(describing: type(of: value))
            }
        }

        private static func hex(_ color: UIColor?) -> String {
            guard let color else { return "nil" }
            var r: CGFloat = 0, g: CGFloat = 0, b: CGFloat = 0, a: CGFloat = 0
            guard color.getRed(&r, green: &g, blue: &b, alpha: &a) else { return "\(color)" }
            return String(format: "#%02X%02X%02X@%.2f", Int(r * 255), Int(g * 255), Int(b * 255), a)
        }
    }
#endif
