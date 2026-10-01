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
    .library(name: "CotejoKit", targets: ["CotejoModel"]),
  ],
  targets: [
    .target(name: "CotejoModel"),
    .testTarget(name: "CotejoModelTests", dependencies: ["CotejoModel"]),
  ]
)
