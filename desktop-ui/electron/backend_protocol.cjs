"use strict";

const MAX_BACKEND_REQUEST_BYTES = 1_000_000;

function serializeBackendArguments(args) {
  if (args === null || typeof args !== "object" || Array.isArray(args)) {
    throw new TypeError("Backend arguments must be a plain object.");
  }
  let prototype;
  try {
    prototype = Object.getPrototypeOf(args);
  } catch {
    throw new TypeError("Backend arguments must be a plain object.");
  }
  if (prototype !== Object.prototype && prototype !== null) {
    throw new TypeError("Backend arguments must be a plain object.");
  }

  let serialized;
  try {
    serialized = JSON.stringify(args);
  } catch {
    throw new Error("Backend arguments must be JSON serializable.");
  }
  if (typeof serialized !== "string") {
    throw new Error("Backend arguments must be JSON serializable.");
  }
  if (Buffer.byteLength(serialized, "utf8") > MAX_BACKEND_REQUEST_BYTES) {
    throw new Error("Backend arguments exceed the 1 MB limit.");
  }
  return serialized;
}

function serializeBackendRequest(id, method, args) {
  // Serialize arguments exactly once: JSON.stringify can invoke getters and
  // toJSON hooks, so validating one snapshot and sending another is unsafe.
  const serializedArgs = serializeBackendArguments(args);
  const serializedId = JSON.stringify(id);
  const serializedMethod = JSON.stringify(method);
  if (typeof serializedId !== "string" || typeof serializedMethod !== "string") {
    throw new Error("Backend request could not be serialized.");
  }
  const serialized = `{"id":${serializedId},"method":${serializedMethod},"args":${serializedArgs}}`;
  // Python reads the terminating newline as part of the protocol line.
  if (Buffer.byteLength(serialized, "utf8") + 1 > MAX_BACKEND_REQUEST_BYTES) {
    throw new Error("Backend request exceeds the 1 MB limit.");
  }
  return serialized;
}


const { TextDecoder } = require("node:util");

function createBoundedLineReader(maxLineBytes, onLine, onOverflow) {
  if (!Number.isSafeInteger(maxLineBytes) || maxLineBytes < 1) {
    throw new TypeError("Maximum line size must be a positive safe integer.");
  }
  if (typeof onLine !== "function" || typeof onOverflow !== "function") {
    throw new TypeError("Line reader callbacks are required.");
  }

  const decoder = new TextDecoder("utf-8", { fatal: true, ignoreBOM: true });
  let pending = "";
  let stopped = false;

  function fail(reason) {
    if (stopped) return;
    stopped = true;
    pending = "";
    onOverflow(reason);
  }

  function consume(chunk) {
    if (stopped) return;
    if (!Buffer.isBuffer(chunk)) {
      throw new TypeError("Line reader chunks must be Buffers.");
    }

    try {
      pending += decoder.decode(chunk, { stream: true });
    } catch {
      fail("invalid-utf8");
      return;
    }
    let newline;
    while ((newline = pending.indexOf("\n")) !== -1) {
      const line = pending.slice(0, newline);
      pending = pending.slice(newline + 1);
      if (Buffer.byteLength(line, "utf8") + 1 > maxLineBytes) {
        fail("oversized");
        return;
      }
      onLine(line);
      if (stopped) return;
    }

    if (Buffer.byteLength(pending, "utf8") >= maxLineBytes) {
      fail("oversized");
    }
  }

  consume.finish = function finish() {
    if (stopped) return;
    try {
      pending += decoder.decode();
    } catch {
      fail("invalid-utf8");
    }
  };

  return consume;
}

module.exports = {
  MAX_BACKEND_REQUEST_BYTES,
  serializeBackendRequest,
  serializeBackendArguments,
  createBoundedLineReader,
};
