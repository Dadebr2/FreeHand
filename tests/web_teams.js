"use strict";
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const { test } = require("node:test");
const vm = require("node:vm");
const script = fs.readFileSync(path.join(__dirname, "../src/freehand/web/teams.js"), "utf8");
const tick = () => new Promise(resolve => setImmediate(resolve));
const walk = function* (node) { yield node; for (const child of node.children) yield* walk(child); };

function harness(lang = "en") {
  const requests = [], timers = new Map(), events = new EventTarget();
  let timerId = 0;
  class Node extends EventTarget {
    constructor(tag) {
      super();
      this.tag = tag;
      this.children = [];
      this.attrs = {};
      this.dataset = {};
      this.value = "";
      this.text = "";
    }
    set innerHTML(_) { assert.fail("Unsafe HTML assignment"); }
    get textContent() { return this.text + this.children.map(x => x.textContent).join(""); }
    set textContent(text) { this.replaceChildren(); this.text = String(text); }
    get firstElementChild() { return this.children[0]; }
    get lastElementChild() { return this.children.at(-1); }
    get isConnected() { return this === document.body || !!this.parent?.isConnected; }
    append(...nodes) { for (const node of nodes) { node.parent = this; this.children.push(node); } }
    replaceChildren(...nodes) {
      this.text = "";
      this.children.forEach(child => { child.parent = null; });
      this.children = [];
      this.append(...nodes);
      if (this.tag === "select") this.value = nodes[0]?.value || "";
    }
    remove() {
      if (this.parent) this.parent.children.splice(this.parent.children.indexOf(this), 1);
      this.parent = null;
    }
    setAttribute(key, value) { this.attrs[key] = String(value); }
    querySelector(tag) { return [...walk(this)].find(node => node.tag === tag); }
    focus() { document.activeElement = this; }
    showModal() { this.open = true; }
    close() { this.open = false; document.activeElement = document.body; this.dispatchEvent(new Event("close")); }
    click() {
      for (let node = this; node; node = node.parent) if (node.disabled || node.hidden) return;
      this.onclick?.();
    }
    set(value) {
      if (this.type === "checkbox") this.checked = value;
      else this.value = value;
      this.onchange?.();
    }
    submit() { this.onsubmit({ preventDefault() {} }); }
  }
  const document = { body: new Node("body"), documentElement: { lang }, createElement: tag => new Node(tag) };
  document.activeElement = document.body;
  const window = {
    addEventListener: events.addEventListener.bind(events),
    removeEventListener: events.removeEventListener.bind(events),
  };
  vm.runInNewContext(script, {
    window, document, setTimeout(fn) { timers.set(++timerId, fn); return timerId; },
    clearTimeout(id) { timers.delete(id); },
  });
  const api = (url, body) => new Promise((resolve, reject) => {
    requests.push({ url, body: JSON.parse(JSON.stringify(body)), resolve, reject });
  });
  function find(pred, root = document.body) {
    const result = [...walk(root)].find(pred);
    assert.ok(result, String(pred));
    return result;
  }
  const label = (name, root) => find(n => n.tag === "label" && n.children.some(c => c.textContent === name), root)
    .children.find(n => ["input", "textarea", "select"].includes(n.tag));
  return {
    open: (sid = "session") => window.FreehandTeams.open(sid, api), close: window.FreehandTeams.close,
    event: name => events.dispatchEvent(new Event(name)), requests, timers, document, find, label,
    button: (name, root) => find(n => n.tag === "button" && n.text === name, root),
    poll() {
      assert.equal(timers.size, 1);
      const [id, fn] = timers.entries().next().value;
      timers.delete(id);
      fn();
    },
    async reply(body, snapshot, index = 0) {
      const [req] = requests.splice(index, 1);
      assert.ok(req, JSON.stringify(body));
      assert.deepEqual(req.body, body);
      if (snapshot instanceof Error) req.reject(snapshot);
      else req.resolve(snapshot);
      await tick();
    },
  };
}

const stats = { attempts: 1, requests: 1, elapsed_s: 8, input_tokens: 1400, output_tokens: 200,
  cost_usd: 0, cost_known: false, usage_complete: false };
const now = Math.floor(Date.now() / 1000);
function job(id, opts = {}) {
  return { id, goal: "Run " + id, created_at: now - 30, updated_at: now, state: "running", phase: "workers",
    workers: [{ id: "writer", task: "Compare <img src=x>", model: "work-model", effort: "high", state: "running",
      worktree: "D:/example/role-1", worktree_ready: true, stats }], stages: {}, usage: stats,
    review: { id: "check", state: "queued", model: "review-model", effort: "low", stats }, ...opts };
}
function snapshot(current = null, others = [], extra = {}) {
  return { job: current, jobs: [current, ...others].filter(Boolean), profiles: {}, trusted: false, ...extra };
}

test("native dialog renders text safely, preserves expansion, and stops polling on navigation", async () => {
  const h = harness();
  const run = job("latest", { result: "<script>never markup</script>" });
  const previous = job("prior");
  h.open("session/with space");
  assert.equal(h.requests[0].url, "/api/sessions/session%2Fwith%20space/teams");
  await h.reply({ action: "state" }, snapshot(run, [previous]));
  const dialog = h.find(n => n.tag === "dialog");
  assert.equal(dialog.attrs["aria-labelledby"], "fh-teams-title");
  assert.match(dialog.textContent, /Compare <img src=x>/);
  assert.match(dialog.textContent, /Unknown/);
  assert.match(dialog.textContent, /Usage may be incomplete/);
  assert.match(dialog.textContent, /work-modelEfforthigh/);
  assert.ok(dialog.textContent.includes("D:/example/role-1"));
  const result = h.find(n => n.tag === "summary" && n.textContent === "Final answer").parent;
  result.open = true;
  h.poll();
  await h.reply({ action: "state" }, snapshot({ ...run, result: "<svg onload=alert(1)>" }, [previous]));
  assert.equal(result.open, true);
  assert.ok(result.textContent.includes("<svg onload=alert(1)>"));
  assert.equal([...walk(dialog)].filter(n => ["svg", "img", "script"].includes(n.tag)).length, 0);
  h.poll();
  h.label("Run history").set("prior");
  assert.equal(h.requests.length, 1);
  await h.reply({ action: "state" }, snapshot(run, [previous]));
  assert.equal(dialog.querySelector("h3"), undefined);
  await h.reply({ action: "state", id: "prior" }, snapshot(previous, [run]));
  assert.equal(dialog.querySelector("h3").textContent, "Run prior");
  h.poll();
  h.event("popstate");
  assert.equal(dialog.open, false);
  h.open("second");
  await h.reply({ action: "state", id: "prior" }, snapshot(previous));
  await h.reply({ action: "state" }, snapshot());
  assert.doesNotMatch(h.document.body.textContent, /Run prior/);
  h.close();
  assert.equal(h.timers.size, 0);
});

test("Portuguese builder saves roles from the catalog, starts a saved profile, and deletes explicitly", async () => {
  const h = harness("pt-BR");
  h.open();
  await h.reply({ action: "state" }, snapshot());
  h.button("Montar equipe").click();
  await h.reply({ action: "catalog" }, { models: [{ id: "analysis", efforts: ["high", "low"] }], skills: ["verify"] });
  const role = h.find(n => n.tag === "legend" && n.textContent === "Função 1").parent;
  h.label("Nome do perfil").set("audit");
  h.label("ID da função", role).set("writer");
  h.label("Instruções da função", role).set("Compare the evidence");
  h.label("Modelo", role).set("analysis");
  h.label("Esforço", role).set("high");
  h.label("Skills por nome", role).set("verify");
  h.button("Adicionar skill", role).click();
  assert.equal(h.button("Adicionar skill", role).disabled, true);
  h.label("Revisão independente", h.find(n => n.className === "fh-team-builder")).set(true);
  const reviewer = h.find(n => n.tag === "legend" && n.textContent === "Revisor").parent;
  h.label("ID da função", reviewer).set("Writer");
  const form = h.button("Salvar perfil").parent.parent.parent;
  form.submit();
  assert.match(h.document.body.textContent, /Use IDs diferentes/);
  assert.equal(h.requests.length, 0);
  h.label("ID da função", reviewer).set("check");
  h.label("Modelo", reviewer).set("analysis");
  h.label("Esforço", reviewer).set("low");
  const profile = { roles: [{ id: "writer", instructions: "Compare the evidence", model: "analysis", effort: "high",
    skills: ["verify"] }], reviewer: { id: "check", instructions: "", model: "analysis", effort: "low", skills: [] } };
  form.submit();
  await h.reply({ action: "save", name: "audit", profile }, snapshot(null, [], { profiles: { audit: profile } }));
  assert.equal(h.label("Perfis salvos").value, "audit");
  h.button("Acompanhamento").click();
  h.label("Perfil da equipe").set("audit");
  h.label("Objetivo").set("Audit");
  assert.equal(h.label("Permitir ferramentas no workspace").disabled, true);
  assert.equal(h.label("Usar uma worktree Git por integrante").disabled, true);
  h.button("Iniciar equipe").parent.parent.parent.submit();
  const run = job("new");
  await h.reply({ action: "start", goal: "Audit", workers: 3, review: false, tools: false, worktree: false,
    profile: "audit" }, snapshot(run, [], { profiles: { audit: profile } }));
  h.button("Montar equipe").click();
  h.button("Excluir perfil").click();
  assert.equal(h.requests.length, 0);
  h.button("Confirmar exclusão").click();
  await h.reply({ action: "delete", name: "audit" }, snapshot(job("other"), [run]));
  assert.equal(h.label("Histórico de execuções").value, "new");
  await h.reply({ action: "state", id: "new" }, snapshot(run));
  h.close();
});

test("acknowledgement follows target and attempt; steering preserves request scope", async () => {
  const h = harness();
  const current = job("run");
  const worker = { ...current.workers[0], state: "interrupted", needs_ack: true };
  const interrupted = { ...current, state: "interrupted", phase: "waiting", workers: [worker] };
  h.open();
  await h.reply({ action: "state" }, snapshot(interrupted));
  const ack = h.find(n => n.tag === "label" && n.textContent.startsWith("I inspected")).firstElementChild;
  const resume = h.button("Resume");
  assert.equal(resume.disabled, true);
  ack.set(true);
  assert.equal(resume.disabled, false);
  h.label("Control target").set("writer"); // Job must be resumed before an individual worker.
  assert.equal(resume.disabled, true);
  h.label("Control target").set("");
  assert.equal(ack.checked, false);
  ack.set(true);
  h.poll();
  await h.reply({ action: "state" }, snapshot({ ...interrupted,
    workers: [{ ...worker, stats: { ...stats, attempts: 2 } }] }));
  assert.equal(ack.checked, false);
  ack.set(true);
  resume.click();
  await h.reply({ action: "resume", id: "run", acknowledge: true }, snapshot(current));
  h.label("Control target").set("writer");
  h.button("Pause").click();
  const pausing = { ...current, workers: [{ ...worker, state: "stopping" }] };
  await h.reply({ action: "pause", id: "run", worker: "writer" }, snapshot(pausing));
  assert.equal(resume.disabled, true);
  h.poll();
  // An individually interrupted worker leaves the job's phase at "workers".
  await h.reply({ action: "state" }, snapshot({ ...interrupted, phase: "workers" }));
  ack.set(true);
  resume.click();
  await h.reply({ action: "resume", id: "run", worker: "writer", acknowledge: true }, snapshot(current));
  h.button("Redirect").click();
  const draft = h.label("Replacement task");
  assert.equal(draft.maxLength, 500);
  draft.set("Use the prior report");
  h.poll();
  await h.reply({ action: "state" }, snapshot(current));
  assert.equal(draft.value, "Use the prior report");
  draft.parent.parent.submit();
  await h.reply({ action: "redirect", id: "run", worker: "writer", text: "Use the prior report" }, snapshot(current));
  h.label("Control target").set("");
  h.button("Message").click();
  const message = h.label("Message to unfinished workers");
  message.set("Review the second exhibit");
  message.parent.parent.submit();
  await h.reply({ action: "message", id: "run", text: "Review the second exhibit" }, new Error("Retry later"));
  assert.equal(message.value, "Review the second exhibit");
  assert.match(h.document.body.textContent, /Retry later/);
  await h.reply({ action: "state" }, snapshot(current));
  h.button("Cancel run or worker").click();
  assert.equal(h.requests.length, 0);
  h.button("Confirm cancellation").click();
  await h.reply({ action: "cancel", id: "run" }, snapshot({ ...current, state: "cancelled", phase: "done" }));
  assert.equal(h.button("Pause").disabled, true);
  h.close();
});

test("trusted workspace choices reset and late poll data cannot replace a mutation", async () => {
  const h = harness();
  h.open();
  await h.reply({ action: "state" }, snapshot(null, [], { trusted: true }));
  const tools = h.label("Allow workspace tools"), tree = h.label("Use one Git worktree per worker");
  assert.equal(tree.disabled, true);
  tools.set(true);
  tree.set(true);
  tools.set(false);
  assert.equal(tree.checked, false);
  tools.set(true);
  tree.set(true);
  h.label("Goal").set("Test");
  h.poll();
  h.button("Start team").parent.parent.parent.submit();
  const run = job("current");
  await h.reply({ action: "start", goal: "Test", workers: 3, review: false, tools: true, worktree: true },
    snapshot(run), 1);
  await h.reply({ action: "state" }, snapshot(job("late")));
  assert.equal(tools.checked, false);
  assert.equal(tree.checked, false);
  assert.match(h.document.body.textContent, /Run current/);
  assert.doesNotMatch(h.document.body.textContent, /Run late/);
  h.poll();
  await h.reply({ action: "state", id: "current" }, new Error("Temporarily offline"));
  assert.equal(h.button("Pause").disabled, true);
  h.poll();
  await h.reply({ action: "state", id: "current" }, snapshot(run));
  assert.equal(h.button("Pause").disabled, false);
  h.close();
});
