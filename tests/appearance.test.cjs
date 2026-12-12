"use strict";

const assert = require("node:assert/strict");
const { spawn } = require("node:child_process");
const fs = require("node:fs");
const http = require("node:http");
const path = require("node:path");
const { test } = require("node:test");

const repo = process.env.FH_APPEARANCE_REPO || process.cwd();
const temp = process.env.FH_APPEARANCE_TEST_TEMP;
const key = "freehand.appearance.v1";
const assets = new Map(["app.css", "appearance.css", "appearance.js", "state.js"].map((file) => [
  "/" + file, fs.readFileSync(path.join(repo, "src/freehand/web", file)),
]));
const check = (condition, failure) => { if (!condition) throw Error(failure); };

async function renderer(otherOrigin) {
  const root = document.documentElement;
  const app = window.FHAppearance;
  const project = "X:\\Fixture\\Orion";
  const otherProject = "/fixture/Atlas";
  const key = "freehand.appearance.v1";
  const defaultTheme = () => root.getAttribute("data-theme");
  const style = () => getComputedStyle(document.querySelector("main"), "::before");
  const input = (name) => document.querySelector('.fh-appearance [name="' + name + '"]');
  const button = (className) => document.querySelector(".fh-appearance .fh-" + className);
  const dialog = () => document.querySelector("dialog.fh-appearance[open]");
  const choose = (name, value, event = "input") => {
    input(name).value = value;
    input(name).dispatchEvent(new Event(event, { bubbles: true }));
  };
  const tick = () => new Promise((resolve) => setTimeout(resolve, 0));
  const notify = [];
  window.addEventListener("fh-appearance", (event) => notify.push(event.detail.scope));
  const violations = [];
  document.addEventListener("securitypolicyviolation", (event) => violations.push(event.violatedDirective));
  const close = async (action) => {
    const closed = new Promise((resolve) => dialog().addEventListener("close", resolve, { once: true }));
    button(action).click();
    await closed;
  };
  const setFile = (file) => {
    const transfer = new DataTransfer();
    transfer.items.add(file);
    input("image").files = transfer.files;
    input("image").dispatchEvent(new Event("change"));
  };
  const ready = async () => {
    for (let i = 0; i < 200 && button("save").disabled; i++) {
      await new Promise((resolve) => setTimeout(resolve, 50));
    }
    check(!button("save").disabled, "image preparation timed out");
  };

  if (!otherOrigin) {
    app.apply(project);
    check(app.name("x:/fixture/orion/", "Base") === "<Orion>", "alias failed after origin changed");
    check(app.color(project) === "#3658a9", "project color failed after origin changed");
    check(defaultTheme() === "light", "project appearance failed after origin changed");
    check(style().backgroundImage.startsWith('url("data:image/webp'), "image failed after origin changed");
    check(root.hasAttribute("data-fh-contrast"), "contrast failed after origin changed");
    app.apply(otherProject);
    check(defaultTheme() === "dark", "global appearance failed after origin changed");
    await fetch("/result", { method: "POST", body: "PASS" });
    return;
  }

  check(defaultTheme() === "dark", "initial app theme lost");
  const initialAccent = getComputedStyle(root).getPropertyValue("--accent");
  app.apply(project);
  const trigger = document.querySelector("#trigger");
  trigger.focus();
  app.open();
  check(dialog().lang === "pt-BR" && document.activeElement.textContent === "Aparência", "dialog focus or language");
  choose("theme", "light");
  await close("cancel");
  check(document.activeElement === trigger && defaultTheme() === "dark" && !notify.length, "cancel changed state");

  app.open();
  choose("background", "gradient");
  choose("first", "#30367f");
  choose("second", "#f5bbd8");
  choose("intensity", "75");
  choose("blur", "12");
  input("tint").click();
  choose("accent", "#5566ff");
  await close("save");
  check(notify.join() === "global", "global save event");
  check(style().backgroundImage.includes("linear-gradient(125deg") && style().filter === "blur(12px)"
    && Number(style().opacity) > 0, "global gradient or strength missing under CSP");
  const accent = getComputedStyle(root).getPropertyValue("--accent");
  check(root.hasAttribute("data-fh-accent") && root.style.getPropertyValue("--fh-accent").trim() === "#5566ff"
    && accent !== initialAccent, "custom accent missing (" + accent + ", "
      + root.style.getPropertyValue("--fh-accent") + ")");

  app.open();
  choose("scope", "project", "change");
  check(input("inherit").checked && input("theme").matches(":disabled"), "project should initially inherit");
  input("inherit").click();
  choose("theme", "light");
  input("contrast").click();
  choose("background", "image");
  button("save").click();
  check(dialog().querySelector(".fh-message").textContent.includes("Selecione"), "missing image accepted");
  setFile(new File(["<svg xmlns='http://www.w3.org/2000/svg'></svg>"], "fake.png", { type: "image/png" }));
  await ready();
  check(dialog().querySelector(".fh-message").textContent.includes("válida"), "SVG passed validation");
  const large = new DataView(new ArrayBuffer(24));
  [0x89504e47, 0x0d0a1a0a, 13, 0x49484452, 8192, 8192].forEach((value, i) => large.setUint32(i * 4, value));
  setFile(new File([large.buffer], "large.png", { type: "image/png" }));
  await ready();
  check(dialog().querySelector(".fh-message").textContent.includes("24 megapixels"), "pixel limit missing");
  const canvas = document.createElement("canvas");
  canvas.width = 2400;
  canvas.height = 1200;
  const ctx = canvas.getContext("2d"), gradient = ctx.createLinearGradient(0, 0, 2400, 1200);
  gradient.addColorStop(0, "#c85590");
  gradient.addColorStop(1, "#3459b7");
  ctx.fillStyle = gradient;
  ctx.fillRect(0, 0, 2400, 1200);
  const original = await new Promise((resolve) => canvas.toBlob(resolve, "image/png"));
  setFile(new File([original], "fixture.png", { type: "image/png" }));
  await ready();
  check(dialog().querySelector(".fh-message").textContent.includes("pronta"), "PNG could not be processed");
  await close("save");
  check(notify.at(-1) === "project" && defaultTheme() === "light", "project theme not applied");
  check(root.hasAttribute("data-fh-contrast"), "project contrast not applied");
  const stored = JSON.parse(localStorage.getItem(key));
  const imageData = stored.projects[0][1].image;
  const image = new Image();
  image.src = imageData;
  await image.decode();
  check(image.naturalWidth === 1920 && image.naturalHeight === 960 && imageData.length < 262_169, "resize/size failed");
  check(style().backgroundImage.includes("data:image/webp"), "wallpaper missing under CSP");
  root.setAttribute("data-theme", "dark");
  await tick();
  check(defaultTheme() === "light", "app theme update replaced project override");
  app.apply(null);
  check(defaultTheme() === "dark" && !root.hasAttribute("data-fh-contrast"), "project appearance leaked");
  app.apply("x:/fixture/orion/");
  check(defaultTheme() === "light", "Windows alias path did not match project appearance");

  app.setBaseTheme("system");
  check(defaultTheme() === "light", "setting the base theme replaced the project override");
  app.apply(otherProject);
  check(defaultTheme() === null, "system appearance not restored on switch");
  app.setBaseTheme("dark");
  app.apply(project);

  app.rename(project, "<Fixture>");
  check(dialog().querySelector(".fh-original").textContent === "<Fixture>", "original name did not render as text");
  input("label").value = "  <Orion>  ";
  input("tint").click();
  choose("color", "#3658a9");
  await close("save");
  check(app.name(project, "Base") === "<Orion>" && app.color(project) === "#3658a9", "identity missing");
  check(app.name(otherProject, "Base") === "Base" && app.color(null) === null, "identity leaked to another project");
  check(notify.at(-1) === "identity", "identity save event missing");

  function blockWrite() { throw new DOMException("full", "QuotaExceededError"); }
  const set = Storage.prototype.setItem;
  Storage.prototype.setItem = blockWrite;
  app.rename(project, "Base");
  button("restore").click();
  button("save").click();
  check(dialog().querySelector(".fh-message").textContent.includes("Não foi possível"), "quota failure not shown");
  check(app.name(project, "Base") === "<Orion>" && notify.length === 3, "failed save changed state");
  Storage.prototype.setItem = set;
  await close("save");
  check(app.name(project, "Base") === "Base" && app.color(project) === null, "identity restore failed");

  app.open();
  choose("scope", "project", "change");
  button("restore").click();
  await close("save");
  check(defaultTheme() === "dark" && style().backgroundImage.includes("linear-gradient"),
    "project restore not inherited");
  app.open();
  button("restore").click();
  await close("save");
  check(!root.hasAttribute("data-fh-background") && !root.hasAttribute("data-fh-accent"),
    "global restore left wallpaper");

  // Reload on a different loopback origin using the repository's existing state adapter.
  const savedState = JSON.stringify({ ...stored, identities: [[project, { label: "<Orion>", color: "#3658a9" }]] });
  localStorage.setItem(key, savedState);
  check(await window.freehandStorage.flush(), "state adapter could not persist fixture");
  check(violations.length === 0, "CSP violation: " + violations.join());
  location.href = otherOrigin;
}

function server(state, report, next = null) {
  const service = http.createServer((req, res) => {
    const csp = "default-src 'self'; img-src 'self' data: blob:; frame-ancestors 'none'";
    const send = (data, mime = "application/javascript; charset=utf-8", status = 200) => {
      res.writeHead(status, { "content-type": mime, "content-security-policy": csp, "cache-control": "no-store" });
      res.end(data);
    };
    if (req.url === "/") return send('<!doctype html><html data-theme="dark"><meta charset="utf-8">'
      + '<link rel="stylesheet" href="/app.css"><link rel="stylesheet" href="/appearance.css">'
      + '<div id="app"><aside id="side"></aside><main><button id="trigger">Aparência</button></main></div>'
      + '<output></output><script src="/seed.js"></script><script src="/state.js"></script>'
      + '<script src="/appearance.js"></script><script src="/fixture.js"></script>', "text/html; charset=utf-8");
    if (req.url === "/seed.js") return send("window.freehandAuthHeaders = () => ({}); window.freehandSavedState = "
      + JSON.stringify(state) + ";");
    if (req.url === "/fixture.js") return send("const check = " + check.toString()
      + ";\n(" + renderer.toString() + ") ("
      + JSON.stringify(next) + ').catch(error => {'
      + ' fetch("/result", { method: "POST", body: "FAIL " + error }); });');
    if (assets.has(req.url)) {
      return send(assets.get(req.url), req.url.endsWith(".css") ? "text/css; charset=utf-8" : undefined);
    }
    if (req.method === "POST" && req.url === "/result") {
      let body = "";
      req.setEncoding("utf8");
      req.on("data", (chunk) => { body += chunk; });
      req.on("end", () => { send("", "text/plain"); report(body); });
      return;
    }
    if (req.method === "POST" && req.url === "/api/workbench/state") {
      let body = "";
      req.setEncoding("utf8");
      req.on("data", (chunk) => { body += chunk; });
      req.on("end", () => {
        Object.assign(state, JSON.parse(body).changes);
        send('{"ok":true}', "application/json");
      });
      return;
    }
    send("", "text/plain", 404);
  });
  return new Promise((resolve) => service.listen(0, "127.0.0.1", () => resolve({
    close() { service.closeAllConnections(); service.close(); }, url: "http://127.0.0.1:" + service.address().port,
  })));
}

function chrome() {
  return [process.env.FH_APPEARANCE_CHROME,
    path.join(process.env.ProgramFiles || "", "Google/Chrome/Application/chrome.exe"),
    path.join(process.env["ProgramFiles(x86)"] || "", "Microsoft/Edge/Application/msedge.exe"),
  ].find((candidate) => candidate && fs.existsSync(candidate));
}

test("appearance under CSP across local service origins", { timeout: 75000 }, async (t) => {
  const bin = chrome();
  assert.ok(bin && temp && path.isAbsolute(temp), "set FH_APPEARANCE_TEST_TEMP and FH_APPEARANCE_CHROME if needed");
  const state = {};
  const verdict = Promise.withResolvers();
  const replica = await server(state, verdict.resolve);
  t.after(() => replica.close());
  const first = await server(state, verdict.resolve, replica.url);
  t.after(() => first.close());
  const profile = fs.mkdtempSync(path.join(temp, "browser-"));
  const child = spawn(bin, ["--headless", "--no-first-run", "--disable-background-networking", "--no-proxy-server",
    "--disable-crash-reporter", "--disable-component-update", "--disable-sync", "--no-default-browser-check",
    "--disable-features=MediaRouter,OptimizationHints", "--user-data-dir=" + profile,
    "--disk-cache-dir=" + path.join(profile, "cache"), first.url],
  { windowsHide: true, stdio: ["ignore", "ignore", "pipe"] });
  t.after(() => {
    if (child.exitCode === null) child.kill();
    child.stderr.destroy();
    child.unref();
  });
  let err = "";
  child.stderr.on("data", (data) => { err = (err + data).slice(-1500); });
  child.on("error", verdict.reject);
  child.on("exit", (code) => verdict.reject(new Error("Browser exited before fixture finished (" + code + ") "
    + err.replace(/[A-Za-z]:\\[^\r\n\]]+/g, "[local path]").slice(0, 700))));
  assert.equal(await verdict.promise, "PASS");
  assert.ok(state[key], "renderer did not save preferences through state.js");
});
