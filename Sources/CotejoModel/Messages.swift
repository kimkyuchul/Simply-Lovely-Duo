//
//  Messages.swift
//  Cotejo
//
//  Created by Kyuchul Kim on 2026-10-01.
//

import Foundation

/// App to host. The names this app answers.
///
/// Carries names only. The host cannot know what a name means and does not need to.
public struct Register: Hashable, Sendable, Codable {
  public let names: [String]

  public init(names: [String]) {
    self.names = names
  }
}

/// Host to app. Call one registered name.
///
/// `name` is whatever a handler registered. Neither the SDK nor the wire knows what it
/// means. A second operation changes the value of this field, not the protocol.
public struct Invoke: Hashable, Sendable, Codable {
  public let requestID: String
  public let name: String
  public let input: JSONValue

  public init(requestID: String, name: String, input: JSONValue = .object([:])) {
    self.requestID = requestID
    self.name = name
    self.input = input
  }
}

/// App to host. The answer to an invoke.
public struct InvokeResult: Hashable, Sendable, Codable {
  public let requestID: String
  public let output: JSONValue?
  public let failure: Failure?

  public init(requestID: String, output: JSONValue? = nil, failure: Failure? = nil) {
    self.requestID = requestID
    self.output = output
    self.failure = failure
  }
}

/// Why a call did not produce an answer.
public struct Failure: Hashable, Sendable, Codable, Error {
  public enum Code: String, Sendable, Codable {
    /// No handler is registered under that name.
    case nameNotFound
    /// The handler raised an error.
    case handlerFailed
    /// No app is connected, or it disconnected while the call was in flight.
    case disconnected
    /// The handler exceeded its deadline.
    case timeout
  }

  public let code: Code
  public let message: String

  public init(code: Code, message: String) {
    self.code = code
    self.message = message
  }
}
