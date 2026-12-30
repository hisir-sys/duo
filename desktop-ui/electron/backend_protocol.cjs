"use strict";

const MAX_BACKEND_REQUEST_BYTES = 1_000_000;

function serializeBackendRequest(id, method, args) {
  const serialized = JSON.stringify({ id, method, args });
  if (typeof serialized !== "string") {
    throw new Error("Backend request could not be serialized.");
  }
  // Python reads the terminating newline as part of the protocol line.
  if (Buffer.byteLength(serialized, "utf8") + 1 > MAX_BACKEND_REQUEST_BYTES) {
    throw new Error("Backend request exceeds the 1 MB limit.");
  }
  return serialized;
}


const { StringDecoder } = require("node:string_decoder");

function createBoundedLineReader(maxLineBytes, onLine, onOverflow) {
  if (!Number.isSafeInteger(maxLineBytes) || maxLineBytes < 1) {
    throw new TypeError("Maximum line size must be a positive safe integer.");
  }
  if (typeof onLine !== "function" || typeof onOverflow !== "function") {
    throw new TypeError("Line reader callbacks are required.");
  }

  const decoder = new StringDecoder("utf8");
  let pending = "";
  let stopped = false;

  function overflow() {
    if (stopped) return;
    stopped = true;
    pending = "";
    onOverflow();
  }

  return function consume(chunk) {
    if (stopped) return;
    if (!Buffer.isBuffer(chunk)) {
      throw new TypeError("Line reader chunks must be Buffers.");
    }

    pending += decoder.write(chunk);
    let newline;
    while ((newline = pending.indexOf("\n")) !== -1) {
      const line = pending.slice(0, newline);
      pending = pending.slice(newline + 1);
      if (Buffer.byteLength(line, "utf8") + 1 > maxLineBytes) {
        overflow();
        return;
      }
      onLine(line);
      if (stopped) return;
    }

    if (Buffer.byteLength(pending, "utf8") >= maxLineBytes) {
      overflow();
    }
  };
}

module.exports = {
  MAX_BACKEND_REQUEST_BYTES,
  serializeBackendRequest,
  createBoundedLineReader,
};
