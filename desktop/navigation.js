"use strict";
const { execFile } = require("node:child_process");
const { promisify } = require("node:util");
const { once } = require("node:events");

function mergeRequest(raw) {
  const u = new URL(raw);
  const match = u.pathname.match(/^\/([\w.-]+(?:\/[\w.-]+)+)\/-\/merge_requests\/([1-9]\d*)\/?$/);
  if (!match || u.protocol !== "https:" || u.username || u.password || u.port || u.search || u.hash)
    throw Error("Use o endereço HTTPS da revisão no GitLab, sem parâmetros.");
  return { host: u.hostname, route: "projects/" + encodeURIComponent(match[1]) + "/merge_requests/" + match[2] };
}

async function gitlab(raw, signal) {
  const { host, route } = mergeRequest(raw);
  async function get(suffix) {
    try {
      const { stdout } = await promisify(execFile)("glab", ["api", "--hostname", host, "--method", "GET", route + suffix],
        { windowsHide: true, signal, timeout: 90000, maxBuffer: 4000000, cwd: require("node:os").homedir() });
      return JSON.parse(stdout);
    } catch {
      signal.throwIfAborted();
      throw Error("Não foi possível ler a revisão. Confira a instalação e o login do glab neste servidor.");
    }
  }
  const meta = await get("");
  const files = await get("/diffs?per_page=100");
  if (!meta.sha || !Array.isArray(files) || files.length !== Number(meta.changes_count)
      || files.some(f => f.too_large || f.collapsed || !f.diff) || (await get("")).sha !== meta.sha)
    throw Error("Alterações incompletas ou revisão atualizada. Verifique a MR e tente novamente.");
  const pages = files.map(f => ({ title: f.new_path, text: f.diff }));
  if (!pages.length || pages.length > 30 || JSON.stringify(pages).length > 165000)
    throw Error("Esta revisão excede a capacidade de leitura integral.");
  return { title: meta.title, sha: meta.sha, pages };
}

async function ready(web, url, signal) {
  const timeout = setTimeout(() => web.stop(), web.getURL() ? 30000 : 300000);
  try {
    signal.throwIfAborted();
    await web.loadURL(url);
    if (web.isLoading()) await once(web, "did-stop-loading", { signal });
    signal.throwIfAborted();
  } finally { clearTimeout(timeout); }
}

async function display(web, title, text, signal) {
  const shell = "data:text/html;charset=utf-8," + encodeURIComponent(
    "<meta charset=utf-8><meta http-equiv=Content-Security-Policy content=\"default-src 'none'; style-src 'unsafe-inline'\">" +
    "<style>body{color-scheme:light dark;font:16px system-ui;margin:2rem}pre{white-space:pre-wrap;overflow-wrap:anywhere}</style>" +
    "<h2></h2><pre></pre>");
  if (web.getURL() !== shell) await ready(web, shell, signal);
  signal.throwIfAborted();
  await web.executeJavaScriptInIsolatedWorld(1001, [{ code:
    "document.querySelector('h2').textContent=" + JSON.stringify(title) +
    ";document.querySelector('pre').textContent=" + JSON.stringify(text) + ";scrollTo(0,0)" }]);
}

async function review(web, url, ask, progress, signal) {
  progress("Abrindo a visualização de leitura…");
  const [, mr] = await Promise.all([display(web, "GitLab", "Consultando a revisão…", signal), gitlab(url, signal)]);
  const links = mr.pages.map(p => p.title);
  await display(web, mr.title, mr.sha + "\n\n" + links.join("\n"), signal);
  const { order } = await ask({ mode: "choose", pages: [{ title: mr.title, sha: mr.sha }], links });
  const plan = [...new Set([...order, ...links.map((_, i) => i + 1)])];
  const pages = [];
  for (const id of plan) {
    signal.throwIfAborted();
    const file = mr.pages[id - 1];
    progress("Lendo " + (pages.length + 1) + "/" + plan.length + " · " + file.title);
    await display(web, file.title, file.text, signal);
    const text = await web.executeJavaScriptInIsolatedWorld(1001, [{ code: "document.querySelector('pre').textContent" }]);
    if (text !== file.text) throw Error("A leitura da alteração ficou incompleta.");
    pages.push({ title: file.title, text });
  }
  return { pages, revision: mr.sha };
}

async function browse(web, origin, ask, progress, signal) {
  const pages = [], seen = new Set(), pending = new Map();
  for (let i = 0; i < 6; i++) {
    signal.throwIfAborted();
    const url = web.getURL();
    if (new URL(url).origin !== origin || web.isLoading()) throw Error("A página mudou. Inicie novamente.");
    seen.add(url);
    const page = await web.executeJavaScriptInIsolatedWorld(1001, [{ code:
      "({title:document.title.slice(0,200),text:document.body.innerText.slice(0,16000)," +
      "links:Array.from(document.links).slice(0,150).map(a=>[a.innerText.trim().slice(0,120),a.href])})" }]);
    if (web.getURL() !== url) throw Error("A página mudou durante a leitura.");
    pages.push({ title: page.title, text: page.text, source: origin + new URL(url).pathname });
    for (const [label, href] of page.links) {
      let target;
      try { target = new URL(href); } catch { continue; }
      target.hash = "";
      if (target.protocol !== "https:" || target.origin !== origin || target.username || target.password ||
          target.search || seen.has(target.href) || target.pathname.length > 400 || pending.size >= 60 ||
          /logout|sign[_-]?out|delete|remove|unsubscribe|revoke|confirm/i.test(target.pathname)) continue;
      pending.set(target.href, label + " " + target.pathname);
    }
    if (!pending.size || i === 5) break;
    progress("Escolhendo o próximo link · " + pages.length + " página(s)");
    const { order } = await ask({ mode: "choose", pages: pages.map(p => ({ ...p, text: p.text.slice(0, 1000) })),
      links: [...pending.values()] });
    if (!order.length) break;
    const next = [...pending.keys()][order[0] - 1];
    if (!pending.delete(next)) throw Error("Link indisponível.");
    await ready(web, next, signal);
  }
  return { pages };
}

module.exports = { mergeRequest, review, browse, display };
