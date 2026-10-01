// swift-tools-version: 6.0

import PackageDescription

let package = Package(
  name: "Cotejo",
  platforms: [
    .iOS(.v16),
    .macOS(.v14),
  ],
  products: [
    // An app links one product. The modules inside it stay separate.
    .library(name: "CotejoKit", targets: ["CotejoModel"]),
  ],
  targets: [
    .target(
      name: "CotejoModel",
      swiftSettings: [.enableUpcomingFeature("StrictConcurrency")]
    ),
    .testTarget(
      name: "CotejoModelTests",
      dependencies: ["CotejoModel"],
      swiftSettings: [.enableUpcomingFeature("StrictConcurrency")]
    ),
  ]
)
