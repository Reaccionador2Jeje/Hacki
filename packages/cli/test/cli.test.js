import test from "node:test";
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";

const cli = new URL("../bin/hacki.js", import.meta.url);

test("prints version", () => {
  const result = spawnSync(process.execPath, [cli.pathname, "--version"], { encoding: "utf8" });
  assert.equal(result.status, 0);
  assert.match(result.stdout, /^0\.1\.0/);
});

test("prints usage", () => {
  const result = spawnSync(process.execPath, [cli.pathname, "--help"], { encoding: "utf8" });
  assert.equal(result.status, 0);
  assert.match(result.stdout, /hacki serve/);
  assert.match(result.stdout, /hacki chat/);
});
