"use strict";
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");
const test = require("node:test");
const source = fs.readFileSync(path.join(__dirname, "../desktop/main.js"), "utf8");
const section = source.slice(source.indexOf("async function warmService"), source.indexOf("let closingSplash"));
const bin = path.join("app", "freehand", "freehand.exe");
const live = { version: "synthetic", build: "fixture", pid: 77 };
const url = "http://127.0.0.1:5678/?token=fixture";
const metadata = { ...live, url, token: "fixture" };

function launch(state = metadata, health = live) {
  const calls = [];
  const context = vm.createContext({ process: { platform: "win32", resourcesPath: "app", env: { FREEHAND_HOME: "h" } },
    DEVELOPMENT: false, URL, AbortSignal, path, app: { getVersion: () => live.version },
    fs: { promises: { readFile: async () => JSON.stringify(state) } },
    fetch: async (address, opts) => {
      calls.push(address);
      assert.equal(opts.redirect, "error");
      assert.equal(opts.headers.Authorization, "Bearer fixture");
      return { ok: true, json: async () => health };
    } });
  vm.runInContext(section, context);
  return { start: context.warmService, calls };
}
test("reuse is limited to an authenticated live instance of the bundled Windows service", async () => {
  const h = launch();
  assert.equal((await h.start(bin)).url, url);
  assert.deepEqual(h.calls, ["http://127.0.0.1:5678/api/ping"]);
  assert.equal(await launch().start("custom.exe"), null);
  for (const item of [{ pid: 78 }, { build: "older" }, { version: "older" }]) {
    assert.equal(await launch(metadata, { ...live, ...item }).start(bin), null);
  }
});
test("never send the local token to a different host, portless endpoint or credentialed URL", async () => {
  for (const target of ["https://example.org/", "http://127.0.0.1/", "http://a@127.0.0.1:99/", "no-url"]) {
    const h = launch({ ...metadata, url: target + "?token=fixture" });
    assert.equal(await h.start(bin), null);
    assert.deepEqual(h.calls, []);
  }
  const h = launch({ ...metadata, token: "other" });
  assert.equal(await h.start(bin), null);
  assert.deepEqual(h.calls, []);
});
