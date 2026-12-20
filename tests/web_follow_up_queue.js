"use strict";

const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const test = require("node:test");
const vm = require("node:vm");

const app = fs.readFileSync(path.join(__dirname, "../src/freehand/web/app.js"), "utf8");

function defer() {
  let resolve, reject;
  const promise = new Promise((yes, no) => { resolve = yes; reject = no; });
  return { promise, resolve, reject };
}

function environment(api) {
  const state = { busy: true, queued_messages: [] };
  const view = { session: "a", state, images: [], files: [], waiting: [], overview: { message_modes: ["queue"] } };
  const input = { value: "", focus() {} };
  const el = () => ({
    dataset: {}, children: [], events: {}, append(...nodes) { this.children.push(...nodes); }, remove() {},
    addEventListener(name, fn) { this.events[name] = fn; }, setAttribute() {},
  });
  const box = el();
  const drafts = {}, draftFiles = {}, draftImages = {};
  const ctx = vm.createContext({
    view, input, api, drafts, draftFiles, draftImages, draftKey: () => view.session, draftsTouched: new Set(),
    splitMessageFiles: (text) => ({ text, files: [] }), setState: (next) => { view.state = next; },
    el, $: () => box, guard: (fn) => fn, setInput: (text) => { input.value = text; },
    saveDrafts() {}, keepDraft() {}, drawThumbs() {}, grow() {}, pendingAttachments: () => [], attachmentReads: [],
    rememberSent() {}, backlog: {}, notice() {}, hidePopup() {}, log: { querySelector: () => null },
    at: (action) => "/api/sessions/" + view.session + "/" + action, withFiles: (text) => text,
  });
  vm.runInContext(app.slice(app.indexOf("function syncOutbox()"), app.indexOf("const runShell =")), ctx);
  return { view, input, ctx, drafts, draftFiles, draftImages };
}

test("failed queue send preserves newly typed text and attachments", async () => {
  const request = defer();
  const e = environment((url, body) => {
    assert.equal(url, "/api/sessions/a/message");
    assert.equal(body.mode, "queue");
    return request.promise;
  });
  e.input.value = "follow-up";
  e.view.images = [{ name: "first", data: "test" }];
  const pending = vm.runInContext('send("queue")', e.ctx);
  assert.equal(e.input.value, "");
  e.input.value = "new draft";
  e.view.images.push({ name: "second", data: "test" });
  request.reject(new Error("sample failure"));
  await pending;
  assert.equal(e.input.value, "follow-up\n\nnew draft");
  assert.equal(Array.from(e.view.images, (image) => image.name).join(","), "second,first");
});

test("late failure restores the originating draft after navigation", async () => {
  const request = defer();
  const e = environment(() => request.promise);
  e.input.value = "from a";
  e.view.files = [{ path: "a.txt" }];
  const pending = vm.runInContext('send("queue")', e.ctx);
  e.view.session = "b";
  e.input.value = "from b";
  e.drafts.a = "saved in a";
  request.reject(new Error("sample failure"));
  await pending;
  assert.equal(e.input.value, "from b");
  assert.equal(e.drafts.a, "from a\n\nsaved in a");
  assert.equal(e.draftFiles.a[0].path, "a.txt");
});

test("late withdrawal acknowledgement cannot overwrite a newer queue state", async () => {
  const request = defer();
  const e = environment((url, body) => {
    assert.equal(url, "/api/sessions/a/unqueue");
    assert.equal(body.queue_id, "picked");
    return request.promise;
  });
  const node = vm.runInContext('waitingNode({id: "picked", mode: "queue", text: "follow-up"})', e.ctx);
  const pending = node.children[1].events.click();
  await Promise.resolve();
  const newer = { busy: false, queued_messages: [{ id: "other" }] };
  e.view.state = newer;
  e.input.value = "typed meanwhile";
  request.resolve({ state: { busy: true, queued_messages: [] } });
  await pending;
  assert.equal(e.view.state, newer);
  assert.equal(e.input.value, "follow-up\n\ntyped meanwhile");
});

test("guided actions insert only into an empty draft of the same conversation", async () => {
  const e = environment(() => assert.fail("drafts never submit"));
  let panel;
  e.ctx.window = { FreehandActions: { open(options) { panel = options; } } };
  e.ctx.ensureSession = async () => true;
  e.ctx.setTimeout = (fn) => fn();
  const body = app.slice(app.indexOf("async function openGuidedActions("), app.indexOf("async function openExtensions()"));
  vm.runInContext(body, e.ctx);
  await vm.runInContext("openGuidedActions()", e.ctx);
  assert.equal(panel.sessionId, "a");
  const request = "/plan add Check our fixture";
  e.input.value = "previous draft";
  assert.equal(panel.insert(request), false);
  assert.equal(e.input.value, "previous draft");
  e.input.value = "";
  e.view.files.push({ path: "test.txt" });
  assert.equal(panel.insert(request), false);
  e.view.files = [];
  e.view.session = "b";
  assert.equal(panel.insert(request), false);
  e.view.session = "a";
  assert.equal(panel.insert(request), true);
  assert.equal(e.input.value, request);
});

test("local actions cannot accidentally include file text or be sent in queue mode", async () => {
  for (const name of ["plan", "goal", "review --independent", "handoff", "automate", "browser", "research"]) {
    const e = environment(() => assert.fail("no request should leave this draft"));
    e.input.value = "/" + name + " status";
    e.view.files.push({ path: "local.txt" });
    await vm.runInContext("send()", e.ctx);
    assert.equal(e.view.files.length, 1);
    e.view.files = [];
    await vm.runInContext('send("queue")', e.ctx);
    assert.equal(e.input.value, "/" + name + " status");
  }
});

test("command help distinguishes local handling from message expansion in both languages", () => {
  const host = { document: { documentElement: { lang: "pt-BR" } } };
  vm.runInNewContext(app.slice(app.indexOf("function commandHelp("), app.indexOf("function help()")), host);
  assert.equal(host.commandHelp({ kind: "local", description: "Plan" }), "Plan");
  assert.equal(host.commandHelp({ kind: "skill", description: "Example" }), "Example (enviado ao modelo)");
  host.document.documentElement.lang = "en";
  assert.equal(host.commandHelp({ kind: "local", description: "Status" }), "Status");
  assert.equal(host.commandHelp({ kind: "builtin", description: "Review" }), "Review (sent to the model)");
});

test("a denied service request preserves the draft and exposes only the diagnostic category", async () => {
  const e = environment(async () => {
    throw Object.assign(new Error("service"), { httpStatus: 500, detail: "PermissionError: 'D:\\profile\\locks\\private.lock'" });
  });
  let info, message;
  e.ctx.recordDiag = (_, value) => { info = value; };
  e.ctx.notice = value => { message = value; };
  e.input.value = "check this";
  await vm.runInContext('send("queue")', e.ctx);
  assert.equal(e.input.value, "check this");
  assert.equal(info, "PermissionError (locks)");
  assert.match(message, /Acesso negado em locks/);
});
