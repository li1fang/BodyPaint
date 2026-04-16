import test from "node:test";
import assert from "node:assert/strict";
import { isWindowsPath, toFetchUrl } from "../src/packet.js";

test("windows paths are routed through local file middleware", () => {
  const raw = "C:\\Projects\\toy-yard\\05_publish\\bodypaint\\demo\\summary\\bodypaint_packet_registry.json";

  assert.equal(isWindowsPath(raw), true);
  assert.equal(
    toFetchUrl(raw),
    `/__bodypaint_file?path=${encodeURIComponent(raw)}`,
  );
});

test("http urls pass through unchanged", () => {
  const raw = "http://localhost:5173/demo.json";

  assert.equal(toFetchUrl(raw), raw);
});

