// swift-tools-version: 6.0

import PackageDescription

let package = Package(
  name: "Cotejo",
  platforms: [
    .iOS(.v17),
    .macOS(.v15),
  ],
  products: [
    // An app links one product. The modules inside it stay separate.
    .library(name: "CotejoKit", targets: ["CotejoKit", "CotejoModel", "CotejoTransport"]),
  ],
  targets: [
    .target(name: "CotejoModel"),
    .target(name: "CotejoTransport"),
    .target(name: "CotejoKit", dependencies: ["CotejoModel", "CotejoTransport"]),
    .testTarget(name: "CotejoModelTests", dependencies: ["CotejoModel"]),
    .testTarget(name: "CotejoTransportTests", dependencies: ["CotejoTransport"]),
    .testTarget(name: "CotejoKitTests", dependencies: ["CotejoKit"]),
  ]
)
