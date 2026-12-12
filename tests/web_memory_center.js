"use strict";
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const { test } = require("node:test");
const vm = require("node:vm");

const script = new vm.Script(fs.readFileSync(path.join(__dirname, "../src/freehand/web/memory-center.js"), "utf8"));
const i18n = new vm.Script(fs.readFileSync(path.join(__dirname, "../src/freehand/web/i18n.js"), "utf8"));
const tick = () => new Promise(resolve => setImmediate(resolve));
const overview = { project: true, notes: [], proposals: [], settings_revision: "revision-1",
  settings: { mode: "manual", budget: 500, learning: false, embeddings: false } };
const filters = { query: "", scope: "all" };
const fakeMarkup = '<img src=x onerror="bad()">';

function harness(lang) {
  class Element extends EventTarget {
    constructor(tag) {
      super();
      Object.assign(this, { tag, children: [], attrs: {}, dataset: {}, text: "", value: "", checked: false });
    }
    set innerHTML(_) { assert.fail("Memory Center must render data as text"); }
    insertAdjacentHTML() { assert.fail("Memory Center must render data as text"); }
    set textContent(value) { this.replaceChildren(); this.text = String(value); }
    get textContent() { return this.text + this.children.map(child => child.textContent).join(""); }
    get valueAsNumber() { return this.value === "" ? NaN : Number(this.value); }
    setAttribute(name, value) { this.attrs[name] = String(value); }
    append(...children) {
      for (const child of children) { child.remove(); child.parent = this; this.children.push(child); }
    }
    replaceChildren(...children) {
      this.text = "";
      for (const child of this.children) child.parent = null;
      this.children = [];
      this.append(...children);
    }
    remove() {
      if (!this.parent) return;
      this.parent.children.splice(this.parent.children.indexOf(this), 1);
      this.parent = null;
    }
    focus() {}
    matches(selectors) {
      return selectors.split(",").some(selector => selector === this.tag ||
        (selector.startsWith("[") && Object.hasOwn(this.attrs, selector.slice(1, -1))));
    }
    closest(selectors) { return this.matches(selectors) ? this : this.parent?.closest(selectors); }
    querySelectorAll(selectors) { return [...walk(this)].slice(1).filter(child => child.matches(selectors)); }
    getAttribute(name) { return this.attrs[name] ?? null; }
    showModal() { this.open = true; }
    close() { this.open = false; setImmediate(() => this.dispatchEvent(new Event("close"))); }
    submit() { return this.onsubmit({ preventDefault() {} }); }
  }
  const document = { body: new Element("body"), documentElement: { lang }, createElement: tag => new Element(tag) };
  const window = {}, pending = [];
  script.runInNewContext({ document, window });
  const api = (endpoint, payload) => new Promise((resolve, reject) => {
    pending.push({ endpoint, payload: JSON.parse(JSON.stringify(payload)), resolve, reject });
  });
  function* walk(el) { yield el; for (const child of el.children) yield* walk(child); }
  function find(predicate, root = document.body) {
    const el = [...walk(root)].find(predicate);
    assert.ok(el, String(predicate));
    return el;
  }
  return {
    document, pending,
    enableGlobalTranslation() {
      document.querySelectorAll = selectors => document.body.querySelectorAll(selectors);
      document.createTreeWalker = root => {
        const textNodes = [...walk(root)].filter(el => el.text).map(el => ({
          parentElement: el, get nodeValue() { return el.text; }, set nodeValue(value) { el.text = value; },
        }));
        return { nextNode() { this.currentNode = textNodes.shift(); return this.currentNode; } };
      };
      const MutationObserver = class { observe() {} };
      i18n.runInNewContext({ document, window, NodeFilter: { SHOW_TEXT: 4 }, MutationObserver });
      window.freehandLanguage("pt-BR");
      return window.freehandTranslate;
    },
    open: (sid = "example/1") => window.FreehandMemory.open(sid, api),
    dialog: () => find(el => el.tag === "dialog" && el.open),
    status: () => find(el => el.attrs.role === "status"),
    button: (name, root) => find(el => el.tag === "button" && el.text === name, root),
    labeled: (name, root) => find(el => el.tag === "label" && el.children[0].text === name, root),
    byTag: tag => find(el => el.tag === tag),
    all: root => [...walk(root)],
    async reply(action, payload, value, sid = "example%2F1") {
      const call = pending.shift();
      assert.ok(call, "Expected " + action);
      assert.equal(call.endpoint, "/api/sessions/" + sid + "/memory-center");
      assert.deepEqual(call.payload, { ...payload, action });
      if (value instanceof Error) call.reject(value); else call.resolve(value);
      await tick();
    },
  };
}

async function open(h, info = overview) {
  h.open();
  await h.reply("overview", filters, info);
}

const buttons = nav => nav.children.map(el => el.text);

test("selects PT-BR when the dialog opens, preserving English and falling back to it for other locales", async () => {
  const h = harness("en-US");
  const initial = { ...overview, notes: [{ id: 19, scope: "project", body: "Saved notes" }] };
  await open(h, initial);
  const english = h.dialog();
  assert.equal(h.byTag("h2").text, "Memory Center");
  assert.equal(h.byTag("nav").attrs["aria-label"], "Memory Center sections");
  assert.deepEqual(buttons(h.byTag("nav")), ["Saved notes", "Proposals", "History search", "Settings"]);

  h.document.documentElement.lang = "pt-BR";
  await open(h, initial);
  assert.equal(english.open, false);
  assert.equal(english.parent, null);
  assert.equal(h.byTag("h2").text, "Central de Memória");
  assert.equal(h.dialog().attrs["aria-labelledby"], h.byTag("h2").id);
  assert.equal(h.byTag("nav").attrs["aria-label"], "Seções da Central de Memória");
  assert.deepEqual(buttons(h.byTag("nav")), ["Notas salvas", "Propostas", "Busca no histórico", "Configurações"]);
  assert.equal(h.byTag("nav").children[0].attrs["aria-pressed"], "true");
  const note = h.byTag("article");
  assert.equal(note.children[1].text, "Saved notes");
  h.button("Editar", note).onclick();
  assert.equal(h.labeled("Nota", note).children[1].value, "Saved notes");
  h.labeled("Nota", note).children[1].value = fakeMarkup;
  h.button("Salvar alterações", note).parent.parent.submit();
  await h.reply("save", { id: 19, expected_body: "Saved notes", expected_scope: "project",
    body: fakeMarkup, scope: "project" }, {});
  await h.reply("overview", filters, { ...overview, notes: [{ id: 19, scope: "project", body: fakeMarkup }] });
  assert.equal(h.byTag("article").children[1].text, fakeMarkup);
  assert.equal(h.status().text, "Nota atualizada.");
  h.button("Fechar").onclick();
  await tick();
  assert.equal(h.document.body.children.length, 0);
  h.document.documentElement.lang = "zh-CN";
  await open(h);
  assert.equal(h.byTag("h2").text, "Memory Center");
});

test("the global renderer does not translate a note that matches registered UI text", async () => {
  const h = harness("en");
  const body = "Close";
  await open(h, { ...overview, notes: [{ id: 1, scope: "project", body }] });
  const translate = h.enableGlobalTranslation();
  assert.equal(translate(body), "Fechar");
  assert.equal(h.byTag("article").children[1].text, body);
});

test("sends only changed settings with the viewed revision and recovers via the localized reload control", async () => {
  const h = harness("pt-BR");
  await open(h);
  h.button("Configurações").onclick();
  await h.reply("overview", filters, overview);
  const save = () => h.byTag("form").submit();
  const limit = () => h.labeled("Limite de contexto (caracteres)").children[1];
  save();
  assert.equal(h.pending.length, 0);
  assert.equal(h.status().text, "Nenhuma configuração foi alterada.");
  limit().value = "650";
  save();
  save();
  assert.equal(h.pending.length, 1);
  const stale = new Error("Memory settings changed or this panel is outdated. "
    + "Reload settings and review before saving.");
  await h.reply("settings", { settings: { budget: 650 }, settings_revision: "revision-1" }, stale);
  assert.match(h.status().text, /painel está desatualizado.*Recarregue e revise/);
  assert.equal(h.status().dataset.error, "true");
  assert.equal(limit().value, "650");
  assert.equal(h.pending.length, 0);

  const updated = { ...overview, settings_revision: "revision-2", settings: { ...overview.settings, budget: 700 } };
  h.button("Recarregar configurações").onclick();
  await h.reply("overview", filters, updated);
  assert.equal(limit().value, 700);
  assert.equal(h.status().dataset.error, "false");
  h.labeled("Usar embeddings locais quando disponíveis").children[1].checked = true;
  save();
  await h.reply("settings", { settings: { embeddings: true }, settings_revision: "revision-2" }, {});
  await h.reply("overview", filters, { ...updated, settings: { ...updated.settings, embeddings: true } });
  assert.equal(h.status().text, "Configurações de memória salvas.");
});

test("PT-BR proposals require explicit confirmation or dismissal and keep text and scope IDs intact", async () => {
  const h = harness("pt");
  const list = { ...overview, project: false, settings: { ...overview.settings, learning: true },
    proposals: [{ id: "proposal-a", body: "Proposals" }, { id: "proposal-b", body: fakeMarkup }] };
  await open(h, list);
  h.button("Propostas").onclick();
  await h.reply("overview", filters, list);
  assert.equal(h.pending.length, 0);
  const first = h.byTag("article");
  const scope = h.labeled("Escopo", first).children[1];
  assert.equal(scope.value, "session");
  assert.deepEqual(scope.children.map(option => [option.value, option.text]),
    [["user", "Usuário / global"], ["session", "Esta conversa"]]);
  const proposal = h.labeled("Nota proposta", first).children[1];
  assert.equal(proposal.value, "Proposals");
  proposal.value = fakeMarkup;
  h.button("Confirmar e salvar", first).parent.parent.submit();
  await h.reply("confirm", { proposal: "proposal-a", scope: "session", body: fakeMarkup }, {});
  const remaining = { ...list, proposals: [list.proposals[1]] };
  await h.reply("overview", filters, remaining);
  assert.equal(h.status().text, "Proposta salva.");
  assert.equal(h.labeled("Nota proposta").children[1].value, fakeMarkup);
  h.button("Descartar").onclick();
  await h.reply("dismiss", { proposal: "proposal-b" }, {});
  await h.reply("overview", filters, { ...list, proposals: [] });
  assert.equal(h.status().text, "Proposta descartada.");
  assert.match(h.dialog().textContent, /Lembre que…/);
});

for (const [lang, tab, includeText, scopeText, countText, role] of [
  ["pt-BR", "Busca no histórico", "Incluir o histórico local do T3 Code", "Escopo", "1 mensagem encontrada", "Usuário"],
  ["en", "History search", "Include local T3 Code history", "Scope", "1 matching messages", "User"],
]) {
  test(lang + ": T3 history is unchecked by default and resets when conversation scope disables it", async () => {
    const h = harness(lang);
    await open(h);
    h.button(tab).onclick();
    await h.reply("overview", filters, overview);
    const label = h.labeled(includeText), t3 = label.children[1];
    const scope = h.labeled(scopeText).children[1];
    assert.equal(scope.value, "project");
    assert.equal(t3.checked, false);
    assert.equal(t3.disabled, false);
    const query = "C:\\Example\\Scope", title = "History search";
    const submit = () => h.byTag("form").submit();
    h.byTag("input").value = query;
    submit();
    await h.reply("history", { query, scope: "project", t3: false }, { results: [] });
    t3.checked = true;
    submit();
    await h.reply("history", { query, scope: "project", t3: true }, {
      results: [{ title, excerpt: fakeMarkup, role: "user", session: query, source: "t3" }], t3: "partial",
    });
    const warning = lang === "pt-BR" ? /histórico do T3 pode estar incompleto/ : /may be incomplete/;
    assert.match(h.dialog().textContent, warning);
    assert.ok(h.all(h.dialog()).some(el => el.text === countText));
    assert.deepEqual(h.byTag("article").children.map(el => el.text), [title, "T3 Code · " + role + " · " + query,
      fakeMarkup]);
    scope.value = "session";
    scope.onchange();
    assert.equal(t3.disabled, true);
    assert.equal(t3.checked, false);
    assert.match(label.title, lang === "pt-BR" ? /escopos de usuário e de projeto/ : /user and project scopes/);
    submit();
    await h.reply("history", { query, scope: "session", t3: false }, { results: [] });
    scope.value = "user";
    scope.onchange();
    assert.equal(t3.disabled, false);
    assert.equal(t3.checked, false);
  });
}

test("a session transition can close the dialog while an overview is still pending", async () => {
  const h = harness("pt-BR");
  h.open();
  const previous = h.dialog();
  // app.js closes open dialogs before changing sessions.
  previous.close();
  h.open("next");
  await h.reply("overview", filters, overview);
  assert.equal(previous.parent, null);
  assert.equal(previous.children.find(el => el.className === "fh-mc-pane").children.length, 0);
  await h.reply("overview", filters, { ...overview, project: false }, "next");
  assert.equal(h.document.body.children.length, 1);
  assert.equal(h.labeled("Escopo").children[1].value, "session");
});
