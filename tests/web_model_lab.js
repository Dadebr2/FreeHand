"use strict";
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const { test } = require("node:test");
const vm = require("node:vm");
const script = fs.readFileSync(path.join(__dirname, "../src/freehand/web/model-lab.js"), "utf8");
const tick = () => new Promise(resolve => setImmediate(resolve));
const walk = function* (node) { yield node; for (const child of node.children) yield* walk(child); };
const primary = { connection: "a", model: "alpha", effort: "high" };
const fallback = { connection: "a", model: "beta" };
const project = { task: "", primary, fallback };
const taskProfile = { task: "Revisão <A>", primary: fallback, fallback: null };
const overview = { active: "a", connections: [{ id: "a", name: "Example A" }, { id: "b", name: "Example B" }],
  favorites: [], profiles: [project, taskProfile] };

function harness(lang, startProfile) {
  const calls = [], confirmations = [];
  let accept = false;
  class Node extends EventTarget {
    constructor(tag) {
      super();
      Object.assign(this, { tag, children: [], attrs: {}, text: "", rawValue: "", hidden: false, disabled: false });
    }
    set innerHTML(_) { assert.fail("Model Lab must render responses as text"); }
    get textContent() { return this.text + this.children.map(node => node.textContent).join(" "); }
    set textContent(text) { this.replaceChildren(); this.text = String(text); }
    get value() { return this.rawValue; }
    set value(value) {
      this.rawValue = this.tag === "select" && !this.children.some(node => node.value === value) ? "" : value;
    }
    get isConnected() { return document.body.contains(this); }
    contains(node) { return [...walk(this)].includes(node); }
    append(...nodes) { for (const node of nodes) { node.parent = this; this.children.push(node); } }
    replaceChildren(...nodes) {
      this.text = "";
      this.children.forEach(node => { node.parent = null; });
      this.children = [];
      this.append(...nodes);
      if (this.tag === "select") this.value = nodes[0]?.value || "";
    }
    remove() {
      this.parent?.children.splice(this.parent.children.indexOf(this), 1);
      this.parent = null;
    }
    setAttribute(name, value) { this.attrs[name] = String(value); }
    removeAttribute(name) { delete this.attrs[name]; }
    focus() { document.activeElement = this; }
    showModal() { this.open = true; this.previousFocus = document.activeElement; this.focus(); }
    close() {
      this.open = false;
      if (this.contains(document.activeElement)) (this.previousFocus?.isConnected ? this.previousFocus : document.body)
        .focus();
      setImmediate(() => this.dispatchEvent(new Event("close")));
    }
    click() {
      if (this.disabled) return;
      this.focus();
      return this.onclick?.();
    }
    set(value) {
      if (this.type === "checkbox") this.checked = value;
      else this.value = value;
      this.oninput?.();
      this.onchange?.();
    }
  }
  const document = { body: new Node("body"), documentElement: { lang }, createElement: tag => new Node(tag) };
  const opener = new Node("button");
  document.body.append(opener);
  opener.focus();
  const window = { confirm(message) { confirmations.push(message); return accept; } };
  vm.runInNewContext(script, { window, document, TextEncoder });
  const call = (action, payload) => new Promise((resolve, reject) => {
    calls.push({ action, payload: JSON.parse(JSON.stringify(payload)), resolve, reject });
  });
  function find(pred, root = document.body) {
    const node = [...walk(root)].find(pred);
    assert.ok(node, String(pred));
    return node;
  }
  const label = (name, root) => find(node => node.tag === "label" && node.children[0]?.text === name, root).children[1];
  return { document, opener, calls, confirmations, find, label, allowConfirmation(value) { accept = value; },
    open: () => window.FreehandModelLab.open(call, startProfile),
    dialog: () => find(node => node.tag === "dialog" && node.open),
    hostDialog() {
      const node = new Node("dialog");
      node.addEventListener("close", () => node.remove(), { once: true });
      document.body.append(node);
      node.showModal();
      return node;
    },
    button: (name, root) => find(node => node.tag === "button" && node.text === name, root),
    status: () => find(node => node.className === "fh-model-lab-status").text,
    async reply(action, payload, value) {
      const pending = calls.shift();
      assert.ok(pending, "Expected " + action);
      assert.equal(pending.action, action);
      assert.deepEqual(pending.payload, payload);
      if (value instanceof Error) pending.reject(value); else pending.resolve(value);
      await tick();
    },
  };
}

async function open(h, info = overview) {
  const shown = h.open();
  await h.reply("overview", {}, info);
  await shown;
  assert.equal(h.calls.length, 0, "Opening the lab must not query the provider");
}

function choose(select, visibleText) {
  const option = select.children.find(node => node.text === visibleText);
  assert.ok(option, visibleText);
  select.set(option.value);
}

test("starts a saved project profile only on explicit activation and restores modal focus", async () => {
  const started = [];
  let complete;
  const h = harness("en-US", task => new Promise(resolve => { started.push(task); complete = resolve; }));
  await open(h);
  const dialog = h.dialog();
  assert.equal(dialog.attrs["aria-labelledby"], "fh-model-lab-title");
  assert.equal(h.document.activeElement.text, "Model Lab");
  assert.match(dialog.textContent, /How to use/);
  const selection = h.label("Saved profile for the new session");
  const start = h.button("Start new session");
  assert.equal(start.disabled, true);
  await start.click();
  choose(selection, "Project default");
  assert.match(h.find(node => node.id === selection.attrs["aria-describedby"]).text, /alpha · high → Example A · beta/);
  h.label("Model ID").set("unsaved-model");
  h.label("Task key for favorites and profiles (optional)").set("unsaved-task");
  assert.deepEqual(started, []);
  const creation = start.click();
  await start.click();
  assert.deepEqual(started, [""]);
  assert.equal(start.attrs["aria-disabled"], "true");
  assert.equal(dialog.open, true);
  assert.equal(h.calls.length, 0);
  complete(true);
  await creation;
  await tick();
  assert.equal(dialog.isConnected, false);
  assert.equal(h.document.activeElement, h.opener);
});

test("PT-BR task selection uses the exact saved key and localizes a retryable host error", async () => {
  const started = [];
  const h = harness("pt-BR", async key => {
    started.push(key);
    if (started.length === 1) throw new Error("The profile's connection changed. Review and save the profile again.");
    return true;
  });
  await open(h);
  const dialog = h.dialog();
  assert.equal(h.document.activeElement.text, "Laboratório de modelos");
  assert.match(dialog.textContent, /Como usar.*chave em branco/s);
  const select = h.label("Perfil salvo para a nova sessão");
  choose(select, "Tarefa: Revisão <A>");
  assert.equal(select.children.some(node => node.tag !== "option"), false);
  const start = h.button("Iniciar nova sessão");
  await start.click();
  assert.equal(dialog.open, true);
  assert.match(h.status(), /conexão do perfil mudou/);
  assert.equal(h.document.activeElement, start);
  await start.click();
  await tick();
  assert.deepEqual(started, [taskProfile.task, taskProfile.task]);
  assert.equal(dialog.isConnected, false);
  assert.equal(h.calls.length, 0);
});

test("a nested fallback confirmation stays open until the host decides whether to start", async () => {
  const started = [];
  let confirm, decision;
  const h = harness("en", key => new Promise(resolve => {
    started.push(key);
    confirm = h.hostDialog();
    decision = resolve;
  }));
  await open(h);
  const lab = h.dialog();
  const select = h.label("Saved profile for the new session");
  choose(select, "Task: Revisão <A>");
  const start = h.button("Start new session");
  const dismissed = start.click();
  assert.equal(lab.open, true);
  assert.equal(confirm.open, true);
  assert.equal(h.document.activeElement, confirm);
  confirm.close();
  decision(false);
  await dismissed;
  assert.equal(lab.open, true);
  assert.equal(h.document.activeElement, start);
  assert.equal(h.status(), "New session canceled.");
  assert.equal(select.children.find(node => node.value === select.value).text, "Task: Revisão <A>");
  const accepted = start.click();
  assert.equal(lab.open, true);
  assert.equal(confirm.open, true);
  confirm.close();
  decision(true);
  await accepted;
  await tick();
  assert.equal(lab.isConnected, false);
  assert.equal(h.document.activeElement, h.opener);
  assert.deepEqual(started, [taskProfile.task, taskProfile.task]);
});

test("profile and favorite editing keep saved selection and mutation payloads separate", async () => {
  const h = harness("en", () => assert.fail("Editing cannot start a session"));
  await open(h);
  const selection = h.label("Saved profile for the new session");
  choose(selection, "Project default");
  const editor = h.find(node => node.tag === "section" && node.children[0].text === "Project and task profiles");
  h.button("Project default", editor).click();
  const fallbackGroup = h.find(node => node.tag === "fieldset" && node.children[0].text === "Fallback model");
  assert.equal(fallbackGroup.hidden, false);
  assert.equal(h.label("Reasoning effort").value, "high");
  h.label("Task key for favorites and profiles (optional)").set("  draft  ");
  const draft = { ...project, task: "draft" };
  h.button("Save profile").click();
  await h.reply("profile", { task: "draft", primary, fallback, allow_failover: true },
    { ...overview, profiles: [...overview.profiles, draft] });
  assert.equal(h.status(), "Profile saved.");
  assert.equal(selection.children.find(node => node.value === selection.value).text, "Project default");
  const updated = { ...overview, profiles: [...overview.profiles, draft], favorites: [{ ...primary, task: "draft" }] };
  h.button("Save primary as favorite").click();
  await h.reply("favorite", { target: primary, enabled: true, task: "draft" }, updated);
  const removeFavorite = h.find(node => node.attrs["aria-label"] === "Remove: Example A · alpha · high · Task: draft");
  removeFavorite.click();
  await h.reply("favorite", { target: primary, enabled: false, task: "draft" }, { ...updated, favorites: [] });
  assert.equal(h.document.activeElement, h.button("Save primary as favorite"));
  h.find(node => node.attrs["aria-label"] === "Remove: Project default").click();
  await h.reply("delete-profile", { task: "" }, { ...overview, profiles: [taskProfile, draft] });
  assert.equal(h.button("Start new session").disabled, true);
  assert.equal(h.calls.length, 0);
});

test("catalog and availability require fresh confirmation and preserve raw effort values", async () => {
  const h = harness("pt-BR");
  await open(h);
  assert.equal(h.button("Iniciar nova sessão").disabled, true);
  assert.match(h.dialog().textContent, /Este aplicativo não inicia sessões/);
  await h.button("Carregar catálogo").click();
  assert.match(h.confirmations.at(-1), /Example A.*conexão selecionada/s);
  assert.equal(h.calls.length, 0);
  h.allowConfirmation(true);
  h.button("Carregar catálogo").click();
  const model = { name: "Alpha", id: "alpha", efforts: ["high", "low"] };
  await h.reply("catalog", { connection: "a", refresh: false },
    { current: "alpha", models: [model], source: "cache" });
  assert.match(h.dialog().textContent, /Origem do catálogo: cache/);
  choose(h.label("Esforço de raciocínio"), "Alto");
  h.button("Atualizar catálogo").click();
  await h.reply("catalog", { connection: "a", refresh: true }, { current: "alpha", models: [model], source: "live" });
  assert.equal(h.label("Esforço de raciocínio").value, "high");
  const probe = h.button("Testar disponibilidade");
  h.allowConfirmation(false);
  await probe.click();
  assert.match(h.confirmations.at(-1), /alpha · Alto.*pode gerar cobrança/s);
  assert.equal(h.calls.length, 0);
  h.allowConfirmation(true);
  probe.click();
  await h.reply("probe", { target: primary, confirm: true }, { items: [{ target: primary, status: "model_not_found",
    latency_ms: 1234, input_tokens: 0 }] });
  assert.match(h.dialog().textContent, /modelo está indisponível.*Latência: 1\.234 ms · Entrada: 0/s);
});

test("comparison sends consented text and targets and renders localized results and usage", async () => {
  const h = harness("pt");
  await open(h, { ...overview, profiles: [] });
  const compare = h.button("Executar comparação");
  await compare.click();
  assert.equal(h.status(), "Adicione pelo menos duas seleções.");
  const model = h.label("ID do modelo");
  const add = h.button("Adicionar modelo principal");
  model.set("alpha");
  await add.click();
  await add.click();
  assert.match(h.status(), /já foram selecionados/);
  model.set("beta");
  await add.click();
  const consent = h.label("Enviar apenas este texto aos modelos acima. As solicitações podem gerar cobrança");
  const prompt = h.label("Texto a enviar para cada modelo selecionado");
  prompt.set("  café 😀  ");
  consent.set(true);
  prompt.set("  café 😀 revisado  ");
  await compare.click();
  assert.equal(h.status(), "Confirme o envio do texto às conexões selecionadas.");
  consent.set(true);
  h.find(node => node.attrs["aria-label"] === "Remover: Example A · beta").click();
  await add.click();
  assert.equal(consent.checked, false);
  prompt.set("á".repeat(4097));
  consent.set(true);
  await compare.click();
  assert.equal(h.status(), "Digite o texto da comparação (até 8192 bytes).");
  assert.equal(h.calls.length, 0);
  prompt.set("  café 😀  ");
  consent.set(true);
  compare.click();
  const targets = [{ connection: "a", model: "alpha" }, fallback];
  await h.reply("compare", { targets, prompt: "  café 😀  ", confirm: true },
    { items: [{ target: targets[0], status: "ok", text: "<img src=x>" }, { target: targets[1], status: "timeout" }] });
  assert.equal(consent.checked, false);
  assert.equal(h.find(node => node.tag === "pre").text, "<img src=x>");
  assert.match(h.dialog().textContent, /Tempo limite excedido/);
  h.button("Carregar uso do projeto").click();
  await h.reply("usage", {}, { partial: true, context: { model: "alpha", input_tokens: 1500, limit_tokens: 8000 },
    models: [{ model: "alpha", calls: 2, measured_calls: 1, input_tokens: 1500, cached_tokens: 0 }] });
  assert.match(h.dialog().textContent, /Entrada: 1\.500 · Limite de contexto configurado: 8\.000/);
  assert.match(h.dialog().textContent, /Histórico parcial.*Chamadas.*2 \(1 com contagem de entrada\)/s);
  assert.equal(h.find(node => node.attrs.role === "region").tabIndex, 0);
});

test("closing and reopening during load scopes callbacks and focus to the current dialog", async () => {
  const h = harness("en");
  const firstLoad = h.open();
  const firstDialog = h.dialog();
  const secondLoad = h.open();
  const secondDialog = h.dialog();
  assert.notEqual(firstDialog, secondDialog);
  await h.reply("overview", {}, overview);
  await h.reply("overview", {}, new Error("Unavailable for this project."));
  await Promise.all([firstLoad, secondLoad]);
  assert.equal(firstDialog.isConnected, false);
  assert.equal(h.status(), "Unavailable for this project.");
  secondDialog.close(); // Native Escape closes the dialog at this boundary.
  await tick();
  assert.equal(h.document.activeElement, h.opener);
});
