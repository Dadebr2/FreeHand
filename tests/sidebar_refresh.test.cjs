"use strict";
const assert = require("node:assert/strict");
const test = require("node:test");
const fs = require("node:fs");
const vm = require("node:vm");

const app = fs.readFileSync("src/freehand/web/app.js", "utf8");
function fixture() {
  const requests = [];
  const context = vm.createContext({
    view: { cwd: null, unfolded: new Set(), models: {}, overview: { projects: [{ sessions: [{ busy: true }] }] } },
    document: { hidden: false, querySelector() { return null; } },
    $: () => ({ contains() { return false; } }),
    api: () => new Promise((resolve, reject) => requests.push({ resolve, reject })),
    URLSearchParams, window: {}, localStorage: { setItem() {} },
    syncModels() {}, drawModel() {}, drawSessions() {}, applyTheme() {}, noticeFinished() {},
    sessionGroups: data => data.projects, setInterval: poll => { context.poll = poll; },
  });
  vm.runInContext(app.slice(app.indexOf("async function loadOverview("), app.indexOf("function sessionGroups(")), context);
  vm.runInContext(app.slice(app.indexOf("let last = Date.now();", app.indexOf("// the sidebar follows")),
    app.indexOf("}, 3000);", app.indexOf("// the sidebar follows")) + 9), context);
  return { requests, context };
}

test("a busy sidebar cannot discard a slow pin refresh on every poll", async () => {
  const { requests, context } = fixture();
  const current = context.view.overview;
  const saved = { ...current, cwd: null, pinned: [{ id: "a" }] };
  const refresh = context.loadOverview();
  context.poll();
  context.poll();
  assert.equal(requests.length, 1);
  requests[0].resolve(saved);
  await refresh;
  assert.equal(context.view.overview, saved);
  context.poll();
  assert.equal(requests.length, 2);
});

test("an earlier response cannot unlock a newer request and polling recovers after failure", async () => {
  const { requests, context } = fixture();
  const a = context.loadOverview();
  const b = context.loadOverview();
  requests[0].resolve({ cwd: null, projects: [] });
  await a;
  context.poll();
  assert.equal(requests.length, 2);
  requests[1].reject(new Error("offline"));
  await assert.rejects(b, /offline/);
  context.poll();
  assert.equal(requests.length, 3);
});
