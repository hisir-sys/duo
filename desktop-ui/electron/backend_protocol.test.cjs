"use strict";

const test = require("node:test");
const assert = require("node:assert/strict");
const {
  MAX_BACKEND_REQUEST_BYTES,
  serializeBackendRequest,
} = require("./backend_protocol.cjs");

test("serializes a valid request envelope", () => {
  const line = serializeBackendRequest(7, "health", { ping: true });
  assert.deepEqual(JSON.parse(line), {
    id: 7,
    method: "health",
    args: { ping: true },
  });
});

test("measures the complete request envelope in UTF-8 bytes", () => {
  const args = { value: "x".repeat(MAX_BACKEND_REQUEST_BYTES - 32) };
  const argsBytes = Buffer.byteLength(JSON.stringify(args), "utf8");
  const requestBytes = Buffer.byteLength(
    JSON.stringify({ id: 1, method: "health", args }),
    "utf8",
  );
  assert.ok(argsBytes < MAX_BACKEND_REQUEST_BYTES);
  assert.ok(requestBytes > MAX_BACKEND_REQUEST_BYTES);
  assert.throws(
    () => serializeBackendRequest(1, "health", args),
    /1 MB limit/,
  );
});

test("rejects multibyte payloads that exceed the UTF-8 byte limit", () => {
  const args = { value: "😀".repeat(250_000) };
  assert.throws(
    () => serializeBackendRequest(1, "health", args),
    /1 MB limit/,
  );
});

test("allows multibyte payloads within the UTF-8 byte limit", () => {
  const line = serializeBackendRequest(1, "health", { value: "界".repeat(100) });
  assert.ok(Buffer.byteLength(line, "utf8") <= MAX_BACKEND_REQUEST_BYTES);
});


test("reserves one byte for the terminating protocol newline", () => {
  const emptyValue = serializeBackendRequest(1, "health", { value: "" });
  const valueBytes = MAX_BACKEND_REQUEST_BYTES - Buffer.byteLength(emptyValue, "utf8");
  const args = { value: "x".repeat(valueBytes) };
  const serialized = JSON.stringify({ id: 1, method: "health", args });
  assert.equal(Buffer.byteLength(serialized, "utf8"), MAX_BACKEND_REQUEST_BYTES);
  assert.throws(
    () => serializeBackendRequest(1, "health", args),
    /1 MB limit/,
  );
});
