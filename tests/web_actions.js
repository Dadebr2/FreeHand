"use strict";
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const { test } = require("node:test");
const vm = require("node:vm");

const script = fs.readFileSync(path.join(__dirname, "../src/freehand/web/actions.js"), "utf8");
const walk = function* (node) { yield node; for (const child of node.children) yield* walk(child); };

function harness(lang = "en", sessionId = "current-session", initialModule) {
  const attempts = [];
  let accept = true;
  class Node extends EventTarget {
    constructor(tag) {
      super();
      Object.assign(this, { tag, children: [], textContent: "", value: "", attrs: {}, checked: false });
      this.classList = { add: name => { this.className = [this.className, name].filter(Boolean).join(" "); } };
    }
    get firstElementChild() { return this.children[0]; }
    set innerHTML(_) { assert.fail("Actions must render only literal text"); }
    append(...nodes) { for (const node of nodes) { node.parent = this; this.children.push(node); } }
    replaceChildren(...nodes) {
      this.children = [];
      this.append(...nodes);
      if (this.tag === "select") this.value = nodes[0]?.value || "";
    }
    setAttribute(name, value) { this.attrs[name] = value; }
    removeAttribute(name) { delete this.attrs[name]; }
    querySelector(tag) { return [...walk(this)].find(node => node.tag === tag); }
    remove() { this.parent.children = this.parent.children.filter(node => node !== this); }
    focus() { document.activeElement = this; }
    showModal() {
      this.open = true;
      this.previousFocus = document.activeElement;
      [...walk(this)].find(node => node.autofocus)?.focus();
    }
    close() {
      this.open = false;
      this.previousFocus.focus();
      this.dispatchEvent(new Event("close"));
    }
    click() { if (!this.disabled) this.dispatchEvent(new Event("click")); }
    set(value) {
      if (this.type === "checkbox") this.checked = value;
      else this.value = value;
      this.dispatchEvent(new Event(this.type === "checkbox" || this.tag === "select" ? "change" : "input"));
    }
  }
  const document = { body: new Node("body"), documentElement: { lang }, createElement: tag => new Node(tag) };
  const opener = new Node("button");
  document.body.append(opener);
  opener.focus();
  const fail = () => assert.fail("Opening, editing, and inserting must not execute or persist commands");
  const window = { fetch: fail, confirm: fail, localStorage: { setItem: fail }, sessionStorage: { setItem: fail } };
  vm.runInNewContext(script, { window, document, URL, fetch: fail });
  const open = () => window.FreehandActions.open({ sessionId, initialModule,
    insert(command) { attempts.push(command); return accept; } });
  function find(pred) {
    const node = [...walk(document.body)].find(pred);
    assert.ok(node, "Expected UI element: " + pred);
    return node;
  }
  const label = name => find(node => node.tag === "label" && node.firstElementChild.textContent === name).children[1];
  const button = name => find(node => node.tag === "button" && node.textContent === name);
  const select = (name, option) => {
    const control = label(name);
    const choice = control.children.find(child => child.textContent === option);
    assert.ok(choice, "Missing option: " + option);
    control.set(choice.value);
  };
  open();
  return { open, opener, document, attempts, label, button, find, select,
    block: () => { accept = false; }, unblock: () => { accept = true; },
    action(module, action) { select("Module", module); select("Action", action); },
    preview: () => label("Command draft").value,
    draft: () => button("Insert as draft"),
    notice: () => find(node => node.attrs.role === "status").textContent,
  };
}

test("only explicit draft insertion calls the host; refusal preserves input and the native dialog", () => {
  const h = harness();
  assert.equal(h.document.activeElement, h.label("Module"));
  h.open();
  assert.equal(h.document.body.children.filter(node => node.tag === "dialog").length, 1);
  h.action("Plan", "Set or replace plan");
  h.draft().click();
  assert.deepEqual(h.attempts, []);
  const steps = h.label("Steps (one per line)");
  steps.set('Check "quotes" and <markup>\n\nUse C:\\example\\file');
  const command = '/plan set ["Check \\"quotes\\" and <markup>","Use C:\\\\example\\\\file"]';
  assert.equal(h.preview(), command);
  assert.deepEqual(h.attempts, []);
  h.block();
  h.draft().click();
  assert.match(h.notice(), /existing draft/);
  assert.equal(h.preview(), command);
  assert.match(steps.value, /<markup>/);
  assert.equal(h.find(node => node.tag === "dialog").open, true);
  h.unblock();
  h.draft().click();
  assert.deepEqual(h.attempts, [command, command]);
  assert.equal(h.document.activeElement, h.opener);
  assert.equal(h.document.body.children.length, 1);
  h.open();
  assert.equal(h.preview(), "/plan status");
  h.button("Close").click();
  assert.deepEqual(h.attempts, [command, command]);
});

test("dialog keystrokes stay out of the Desktop shortcuts and keep native defaults", () => {
  const h = harness();
  const dialog = h.find(node => node.tag === "dialog");
  const escape = new Event("keydown", { bubbles: true, cancelable: true });
  let stopped = false;
  escape.stopPropagation = () => { stopped = true; };
  dialog.dispatchEvent(escape);
  assert.equal(stopped, true);
  assert.equal(escape.defaultPrevented, false);
  assert.deepEqual(h.attempts, []);
});

test("plan and goal match the local objective syntax and reject malformed entries", () => {
  const h = harness();
  h.action("Plan", "Set or replace plan");
  h.label("Steps (one per line)").set("duplicate\nduplicate");
  assert.equal(h.preview(), "");
  h.button("Use example").click();
  assert.equal(h.preview(), '/plan set ["Reproduce the failure","Fix the parser"]');
  h.action("Plan", "Mark step done");
  h.label("Step number").set("3 extra");
  assert.equal(h.draft().disabled, true);
  h.label("Step number").set("3");
  assert.equal(h.preview(), "/plan done 3");
  h.select("Action", "Reopen a step");
  h.label("Step number").set("1");
  assert.equal(h.preview(), "/plan reopen 1");
  h.select("Action", "Add a step");
  h.button("Use example").click();
  assert.equal(h.preview(), "/plan add Reproduce the failure");

  h.action("Goal", "Set or replace goal");
  h.button("Use example").click();
  assert.equal(h.preview(), '/goal set {"objective":"Reject empty input","criteria":'
    + '["Empty input returns an error","Parser tests pass"]}');
  h.select("Action", "Run goal");
  assert.equal(h.preview(), "/goal run 2");
  h.select("Maximum iterations", "4");
  assert.equal(h.preview(), "/goal run 4");
  h.select("Action", "Record evidence");
  h.label("Criterion number").set("1");
  h.label("Observed evidence").set("Fixture failed as expected.\nExit code: 2.");
  assert.equal(h.preview(), "/goal verify 1 Fixture failed as expected.\nExit code: 2.");
  h.select("Action", "Reopen a criterion");
  h.label("Criterion number").set("2");
  assert.equal(h.preview(), "/goal reopen 2");
  h.select("Action", "Show status");
  assert.equal(h.preview(), "/goal status");
});

test("plan rename validates the step number and text and only inserts a draft", () => {
  const h = harness();
  h.action("Plan", "Rename a step");
  const number = h.label("Step number");
  const title = h.label("New step text");
  number.set("21");
  title.set("Inspect output");
  assert.equal(h.preview(), "");
  number.set("2");
  for (const text of ["", "a".repeat(501), "First line\nSecond line"]) {
    title.set(text);
    assert.equal(h.preview(), "");
  }
  title.set('Inspect "quoted" output');
  const command = '/plan rename 2 Inspect "quoted" output';
  assert.equal(h.preview(), command);
  assert.deepEqual(h.attempts, []);
  h.draft().click();
  assert.deepEqual(h.attempts, [command]);
});

test("independent review preserves the pasted scope, including diff separators, as one literal request", () => {
  const h = harness();
  h.action("Independent review", "Request review");
  const model = h.label("Reviewer model ID");
  model.set("-- model");
  h.label("Scope and evidence").set("Check the parser.\n--\n<script>literal</script>");
  assert.equal(h.preview(), "");
  model.set("provider/reviewer:preview");
  assert.equal(h.preview(), "/review --independent --model provider/reviewer:preview -- "
    + "Check the parser.\n--\n<script>literal</script>");
  h.label("Effort advertised for the model (optional)").set("high");
  assert.equal(h.preview(), "/review --independent --model provider/reviewer:preview --effort high -- "
    + "Check the parser.\n--\n<script>literal</script>");
});

test("handoff identifies the current session and accepts only different sessions and full receipts", () => {
  const h = harness();
  const receipt = "123a".repeat(8);
  h.action("Manual handoff", "Stage a handoff");
  assert.equal(h.find(node => node.tag === "code").textContent, "current-session");
  h.button("Use example").click();
  assert.equal(h.preview(), "");
  h.label("Destination session ID").set("CURRENT-SESSION");
  assert.match(h.notice(), /different/);
  h.label("Destination session ID").set("destination_1");
  h.label("Remaining tasks (one per line, optional)").set("");
  assert.equal(h.preview(), '/handoff send destination_1 {"summary":"Parser fix prepared",'
    + '"status":"Focused tests passed","tasks":[]}');
  h.select("Action", "Receive a handoff");
  h.label("Source session ID").set("source_1");
  h.label("Handoff receipt ID").set(receipt.slice(0, 16));
  assert.equal(h.preview(), "");
  h.label("Handoff receipt ID").set(receipt);
  assert.equal(h.preview(), "/handoff receive source_1 " + receipt);
  h.select("Action", "Show a received handoff");
  h.label("Handoff receipt ID").set(receipt);
  assert.equal(h.preview(), "/handoff show " + receipt);

  const noSession = harness("en", "");
  noSession.action("Manual handoff", "Show a received handoff");
  noSession.label("Handoff receipt ID").set(receipt);
  assert.equal(noSession.draft().disabled, true);
  assert.match(noSession.notice(), /Open a local session/);
});

test("schedule preview supports the documented cadences and leaves confirmation manual", () => {
  const h = harness();
  const prompt = "Write a date-based riddle.";
  const build = (action, expected) => {
    h.action("Schedules", action);
    h.button("Use example").click();
    assert.equal(h.preview(), expected + " -- " + prompt);
  };
  build("Preview interval", "/automate preview every 6h");
  h.label("Interval").set("4m");
  assert.equal(h.preview(), "");
  h.label("Interval").set("744h");
  assert.equal(h.preview(), "/automate preview every 744h -- " + prompt);
  build("Preview once", "/automate preview once 2030-01-07T09:00Z");
  h.label("Time zone (optional)").set("UTC");
  assert.equal(h.preview(), "");
  assert.match(h.notice(), /offset/);
  h.label("Date and time (ISO 8601)").set("2030-02-30T09:00");
  assert.equal(h.preview(), "");
  h.label("Date and time (ISO 8601)").set("2030-02-28T09:00");
  assert.equal(h.preview(), "/automate preview once 2030-02-28T09:00 --tz UTC -- " + prompt);
  build("Preview daily", "/automate preview daily 08:30");
  h.label("Time zone (optional)").set("+05:30");
  assert.equal(h.preview(), "/automate preview daily 08:30 --tz +05:30 -- " + prompt);
  h.label("Time zone (optional)").set("+99:30");
  assert.equal(h.preview(), "");
  build("Preview weekly", "/automate preview weekly mon 08:30");
  h.select("Day of week", "Friday");
  h.label("Time zone (optional)").set("America/Sao_Paulo");
  h.select("Missed occurrence", "Allow up to one hour late");
  h.label("Allow the scheduled time tool (scheduled_time)").set(true);
  assert.equal(h.preview(), "/automate preview weekly fri 08:30 --tz America/Sao_Paulo --missed latest"
    + " --tool scheduled_time -- " + prompt);
  assert.ok(!h.label("Action").children.some(option => /confirm/i.test(option.textContent)));
  const id = "defa".repeat(4);
  h.select("Action", "Show status");
  assert.equal(h.preview(), "/automate status");
  h.label("Schedule ID (optional)").set(id);
  assert.equal(h.preview(), "/automate status " + id);
  for (const [label, cmd] of [["Show history", "history"], ["Pause a schedule", "pause"],
    ["Resume a schedule", "resume"], ["Cancel a schedule", "cancel"]]) {
    h.select("Action", label);
    h.label("Schedule ID").set(id);
    assert.equal(h.preview(), "/automate " + cmd + " " + id);
  }
  assert.deepEqual(h.attempts, []);
});

test("sidebar reader opens on public URL without sending a command", () => {
  const h = harness("en", "current-session", "browser");
  h.label("Public HTTPS URL").set("https://example.org/");
  assert.equal(h.preview(), "/browser open https://example.org/");
  assert.deepEqual(h.attempts, []);
});

test("browser and research keep public URLs as text and reject bad URL and separator syntax", () => {
  const h = harness();
  h.action("Browser", "Open a page");
  h.button("Use example").click();
  assert.equal(h.preview(), "/browser open https://www.iana.org/help/example-domains");
  for (const url of ["https://u@example.com/", "https://@example.com/", "https://example.com:8080/",
    "http://example.com/", "https:///example.com/", "https://example.com/%zz", "https://example.com/ x"]) {
    h.label("Public HTTPS URL").set(url);
    assert.equal(h.preview(), "", url);
  }
  h.select("Action", "List links");
  assert.equal(h.preview(), "/browser links");
  h.select("Action", "Follow a link");
  h.label("Link number").set("2");
  assert.equal(h.preview(), "/browser follow 2");
  h.select("Action", "Show page text");
  assert.equal(h.preview(), "/browser text");
  h.label("Text page number (optional)").set("2");
  assert.equal(h.preview(), "/browser text 2");
  h.select("Action", "Find text");
  h.button("Use example").click();
  assert.equal(h.preview(), "/browser find Example Domain");
  h.select("Action", "Read up to five pages");
  h.button("Use example").click();
  assert.equal(h.preview(), "/browser crawl https://www.iana.org/help/example-domains");
  h.select("Action", "Clear the current page");
  assert.equal(h.preview(), "/browser clear");
  h.action("Research", "Synthesize sources");
  h.button("Use example").click();
  assert.equal(h.preview(), "/research What are example domains for? -- https://www.iana.org/help/example-domains");
  const urls = h.label("Public HTTPS URLs (one per line)");
  urls.set("https://example.com/\nhttps://example.org/?x=a%20b");
  assert.equal(h.preview(), "/research What are example domains for? -- https://example.com/ https://example.org/?x=a%20b");
  h.label("Research question").set("what -- now?");
  assert.equal(h.preview(), "");
  h.label("Research question").set("What changed?");
  urls.set(Array.from({ length: 6 }, (_, i) => "https://example.org/" + i).join("\n"));
  assert.equal(h.preview(), "");
});

test("PT-BR uses local labels and examples while drafting the same command syntax", () => {
  const h = harness("pt-BR");
  h.select("Módulo", "Pesquisa");
  h.button("Usar exemplo").click();
  const expected = "/research Para que servem os domínios de exemplo? -- https://www.iana.org/help/example-domains";
  assert.equal(h.label("Rascunho do comando").value, expected);
  assert.deepEqual(h.attempts, []);
  h.button("Inserir como rascunho").click();
  assert.deepEqual(h.attempts, [expected]);
});
