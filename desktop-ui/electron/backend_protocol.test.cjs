"use strict";

const test = require("node:test");
const assert = require("node:assert/strict");
const {
  MAX_BACKEND_REQUEST_BYTES,
  serializeBackendRequest,
  serializeBackendArguments,
  createBoundedLineReader,
} = require("./backend_protocol.cjs");

test("serializes a valid request envelope", () => {
  const line = serializeBackendRequest(7, "health", { ping: true });
  assert.deepEqual(JSON.parse(line), {
    id: 7,
    method: "health",
    args: { ping: true },
  });
});

test("rejects request ids that Python cannot safely accept", () => {
  for (const id of [true, 1.5, Number.NaN, Number.MAX_SAFE_INTEGER + 1, "", "x".repeat(129), "bad\nvalue"]) {
    assert.throws(() => serializeBackendRequest(id, "health", {}), /request id/);
  }
});

test("rejects invalid backend method names before serialization", () => {
  for (const method of [null, "", "   ", "x".repeat(129), "bad\nmethod"]) {
    assert.throws(() => serializeBackendRequest(1, method, {}), /Backend method/);
  }
});

test("rejects ASCII control characters in request ids and methods", () => {
  for (const value of ["line\nbreak", "tab\tvalue", "nul\0byte", "delete\u007f"]) {
    assert.throws(() => serializeBackendRequest(value, "health", {}), /request id/);
    assert.throws(() => serializeBackendRequest(1, value, {}), /Backend method/);
  }
});

test("serializes getter-backed request arguments only once", () => {
  let reads = 0;
  const args = {
    get value() {
      reads += 1;
      return "stable";
    },
  };

  const line = serializeBackendRequest(9, "health", args);

  assert.deepEqual(JSON.parse(line), {
    id: 9,
    method: "health",
    args: { value: "stable" },
  });
  assert.equal(reads, 1);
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


test("reads complete UTF-8 lines across fragmented chunks", () => {
  const lines = [];
  let overflowed = false;
  const consume = createBoundedLineReader(100, line => lines.push(line), () => {
    overflowed = true;
  });
  const bytes = Buffer.from('{"value":"😀"}\n', "utf8");
  const split = bytes.indexOf(0xf0) + 2;
  consume(bytes.subarray(0, split));
  consume(bytes.subarray(split));
  assert.deepEqual(lines, ['{"value":"😀"}']);
  assert.equal(overflowed, false);
});

test("accepts a line exactly at the configured byte limit", () => {
  const lines = [];
  let overflowed = false;
  const consume = createBoundedLineReader(4, line => lines.push(line), () => {
    overflowed = true;
  });
  consume(Buffer.from("123"));
  consume(Buffer.from("\n"));
  assert.deepEqual(lines, ["123"]);
  assert.equal(overflowed, false);
});

test("rejects an oversized unterminated response before newline arrives", () => {
  let overflowCount = 0;
  const consume = createBoundedLineReader(4, () => {}, () => {
    overflowCount += 1;
  });
  consume(Buffer.from("1234"));
  consume(Buffer.from("5678"));
  assert.equal(overflowCount, 1);
});

test("rejects a completed line whose newline-inclusive size is too large", () => {
  let overflowed = false;
  const consume = createBoundedLineReader(4, () => {}, () => {
    overflowed = true;
  });
  consume(Buffer.from("1234\n"));
  assert.equal(overflowed, true);
});


test("rejects malformed UTF-8 backend output", () => {
  let failure = "";
  const lines = [];
  const consume = createBoundedLineReader(100, line => lines.push(line), reason => {
    failure = reason;
  });
  consume(Buffer.from([0x7b, 0x22, 0x76, 0x22, 0x3a, 0x22, 0xc3, 0x28, 0x22, 0x7d, 0x0a]));
  assert.equal(failure, "invalid-utf8");
  assert.deepEqual(lines, []);
});

test("accepts a multibyte UTF-8 sequence split across chunks", () => {
  const lines = [];
  let failure = "";
  const consume = createBoundedLineReader(100, line => lines.push(line), reason => {
    failure = reason;
  });
  const bytes = Buffer.from('{"value":"😀"}\n', "utf8");
  const split = bytes.indexOf(0xf0) + 2;
  consume(bytes.subarray(0, split));
  consume(bytes.subarray(split));
  assert.deepEqual(lines, ['{"value":"😀"}']);
  assert.equal(failure, "");
});


test("rejects a truncated UTF-8 sequence when the stream ends", () => {
  let failure = "";
  const consume = createBoundedLineReader(100, () => {}, reason => {
    failure = reason;
  });
  consume(Buffer.from([0x7b, 0x22, 0x76, 0x22, 0x3a, 0x22, 0xc3]));
  consume.finish();
  assert.equal(failure, "invalid-utf8");
});


test("accepts plain JSON backend arguments", () => {
  assert.equal(serializeBackendArguments({ task: "build", count: 2 }), '{"task":"build","count":2}');
  assert.equal(serializeBackendArguments(Object.assign(Object.create(null), { safe: true })), '{"safe":true}');
});

test("rejects non-plain backend argument values", () => {
  for (const value of [null, [], "text", 7, new Date(), new Map()]) {
    assert.throws(() => serializeBackendArguments(value), /plain object/);
  }
});

test("rejects circular and non-serializable backend arguments", () => {
  const circular = {};
  circular.self = circular;
  assert.throws(() => serializeBackendArguments(circular), /JSON serializable/);
  assert.throws(() => serializeBackendArguments({
    toJSON() { return undefined; },
  }), /JSON serializable/);
});

test("measures backend argument limits in UTF-8 bytes", () => {
  assert.throws(
    () => serializeBackendArguments({ value: "😀".repeat(250_000) }),
    /1 MB limit/,
  );
});


test("request serialization rejects invalid argument envelopes", () => {
  assert.throws(() => serializeBackendRequest(1, "health", []), /plain object/);
  const circular = {};
  circular.self = circular;
  assert.throws(() => serializeBackendRequest(1, "health", circular), /JSON serializable/);
});
