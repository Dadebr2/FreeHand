"use strict";
const assert = require("node:assert/strict");
const {readFileSync} = require("node:fs");
const path = require("node:path");
const {test} = require("node:test");
const vm = require("node:vm");

const script = readFileSync(path.join(process.cwd(), "src/freehand/web/performance-panel.js"), "utf8");
const walk = function* (node) { yield node; for (const child of node.children) yield* walk(child); };

function harness() {
  let now = 0;
  let payload;
  const window = {};
  class Node {
    constructor(tag) { Object.assign(this, {tag, children: [], attrs: {}, listeners: {}, text: ""}); }
    set innerHTML(_) { assert.fail("The panel must render without HTML interpolation"); }
    set textContent(value) { this.text = value; }
    get textContent() { return [this.text, ...this.children.map(child => child.textContent)].join(" "); }
    setAttribute(key, value) { this.attrs[key] = value; }
    append(...children) { this.children.push(...children); }
    replaceChildren(...children) { this.children = children; }
    addEventListener(key, fn) { this.listeners[key] = fn; }
    click() { if (!this.disabled) this.listeners.click?.(); }
    remove() { body.children.splice(body.children.indexOf(this), 1); }
    showModal() { this.open = true; }
    close() { this.open = false; }
  }
  const body = new Node("body");
  vm.runInNewContext(script, {window, document: {body, createElement: tag => new Node(tag)},
    performance: {now: () => now}, Blob, URL: {createObjectURL(blob) { payload = blob; return "blob:test"; }},
    setTimeout() {}});
  const {open, update} = window.FHPerformance;
  const use = (id = "private-session-test") => update({sessionKey: id, active: true});
  const event = (at, seq, type, properties = {}, id = "private-session-test") => {
    now = at;
    update({sessionKey: id, event: {seq, type, ...properties}});
  };
  const button = () => [...walk(body)].find(node => node.tag === "button" && /Exportar/u.test(node.text));
  const exported = async () => { payload = null; button().click(); return payload && JSON.parse(await payload.text()); };
  return {open, update, use, event, body, button, exported};
}

test("desktop separates first model, first text, tool interval, checkpoint report and end", async () => {
  const h = harness();
  h.use();
  h.open();
  assert.equal(h.body.children[0].attrs["aria-labelledby"], "fh-perf-title");
  assert.equal(h.button().disabled, true);
  h.event(1000, 1, "user", {text: "secret prompt"});
  assert.match(h.body.textContent, /Aguardando chamada/);
  h.event(1210, 2, "model_call");
  h.event(1420, 3, "reasoning", {delta: "hidden reasoning"});
  h.event(1500, 4, "text", {delta: " \n"});
  h.event(1715, 5, "text", {delta: "secret answer"});
  h.event(1750, 6, "block_end");
  h.event(1850, 7, "tool_start", {name: "secret tool", args: {path: "secret path"}});
  h.event(1880, 8, "user", {queued: true, text: "secret steering"});
  h.event(2290, 9, "tool_end", {output: "secret output", ok: false});
  h.event(2500, 10, "model_call");
  h.event(2620, 11, "text", {delta: "second answer"});
  h.event(2700, 12, "snapshot_warning", {message: "secret warning"});
  h.event(2750, 13, "changes", {files: ["secret file"], commit: "secret hash"});
  h.event(2830, 14, "turn_end", {status: "replied", elapsed_s: 12, summary: "secret summary"});
  h.event(3000, 15, "idle");
  const data = await h.exported();
  assert.equal(data.desktop.firstModelMs, 200);
  assert.equal(data.desktop.firstTextMs, 700);
  assert.equal(data.desktop.elapsedMs, 1800);
  assert.equal(data.desktop.modelCallsStarted, 2);
  assert.equal(data.desktop.toolsEnded, 1);
  assert.equal(data.desktop.bucketMs, 100);
  assert.deepEqual(data.desktop.timeline.map(mark => mark.kind), ["accepted", "model_start", "first_text",
    "tool_start", "tool_error", "model_start", "checkpoint_warning", "checkpoint_changes", "end"]);
  assert.equal(data.desktop.timeline[4].durationMs, 400);
  assert.equal(data.desktop.timeline[7].durationMs, null);
  assert.match(h.body.textContent, /Concluído/);
  assert.doesNotMatch(JSON.stringify(data) + h.body.textContent, /secret|private-session/);
  h.open();
  assert.equal(h.body.children.length, 1);
});

test("replayed/out-of-order events, external history and local command text cannot fill measurements", async () => {
  const h = harness();
  h.use();
  h.open();
  h.event(20, 1, "external", {history: [{type: "user"}, {type: "text", delta: "CLI"}]});
  h.event(100, 2, "user");
  h.event(200, 3, "text", {delta: "local answer"});
  h.event(300, 4, "turn_end", {status: "replied"});
  assert.equal(await h.exported(), null);
  h.event(400, 5, "user");
  h.event(520, 6, "model_call");
  h.event(900, 6, "text", {delta: "duplicate"});
  h.event(1000, 7, "tool_start");
  h.event(1300, 8, "turn_end", {status: "interrupted"});
  const done = (await h.exported()).desktop;
  assert.equal(done.firstTextMs, null);
  assert.equal(done.toolsEnded, 0);
  assert.match(h.body.textContent, /Interrompido/);
  h.event(1420, 9, "user");
  h.event(1520, 10, "model_call");
  h.update({sessionKey: "private-session-test", reset: true});
  h.event(2100, 11, "text", {delta: "new fragment"});
  assert.deepEqual((await h.exported()).desktop, done);
  assert.match(h.body.textContent, /observação foi interrompida/);
});

test("switching sessions separates desktop timings and journal, which is scrubbed again before export", async () => {
  const h = harness();
  h.use();
  h.open();
  h.event(100, 1, "user");
  h.event(200, 2, "model_call");
  h.use("other");
  assert.equal(h.button().disabled, true);
  h.update({sessionKey: "other", journal: {status: "ok", partial: true, private: "secret",
    modelCalls: [{purpose: "response", durationMs: 1500, model: "secret"},
      {purpose: "compaction", durationMs: null}, {purpose: "secret-purpose", durationMs: 800}]}});
  assert.match(h.body.textContent, /desktop, CLI e outros clientes/);
  assert.match(h.body.textContent, /Leitura parcial/);
  const data = await h.exported();
  assert.equal(data.desktop, null);
  assert.deepEqual(data.journal.modelCalls, [{purpose: "response", durationMs: 1500},
    {purpose: "compaction", durationMs: null}]);
  assert.doesNotMatch(JSON.stringify(data), /secret|other/);
  h.use();
  assert.equal((await h.exported()).journal, null);
  h.update({sessionKey: null, active: true});
  assert.equal(h.button().disabled, true);
});

test("timeline is bounded while call totals and the final event survive", async () => {
  const h = harness();
  h.use();
  h.open();
  h.event(0, 1, "user");
  for (let i = 2; i < 200; i++) h.event(i * 200, i, "model_call");
  h.event(40000, 200, "turn_end", {status: "arbitrary secret"});
  const {desktop} = await h.exported();
  assert.equal(desktop.modelCallsStarted, 198);
  assert.equal(desktop.timeline.length, 160);
  assert.equal(desktop.omittedMarks, 40);
  assert.equal(desktop.timeline.at(-1).kind, "end");
  assert.equal(desktop.outcome, "other");
});
