// swift-tools-version: 6.0

import PackageDescription

let package = Package(
  name: "CotejoHost",
  platforms: [
    .macOS(.v15),
  ],
  products: [
    .library(name: "CotejoHostService", targets: ["CotejoHostService"]),
  ],
  dependencies: [
    // The host depends on the SDK package, never the reverse. SPM refuses a cycle, so the
    // direction is a resolution-time error rather than a rule someone has to remember.
    .package(name: "Cotejo", path: ".."),
  ],
  targets: [
    .target(
      name: "CotejoHostService",
      dependencies: [.product(name: "CotejoKit", package: "Cotejo")]
    ),
    .testTarget(name: "CotejoHostServiceTests", dependencies: ["CotejoHostService"]),
  ]
)
