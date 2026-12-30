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

module.exports = {
  MAX_BACKEND_REQUEST_BYTES,
  serializeBackendRequest,
};
