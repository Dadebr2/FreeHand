"use strict";
const panes = new WeakMap();

function address(raw) {
  try {
    const u = new URL(raw);
    if (u.protocol === "https:" && !u.username && !u.password) return u.href;
  } catch {}
  return null;
}

function create(win) {
  const { WebContentsView, session } = require("electron");
  const isolated = session.fromPartition("fh-browser-" + require("node:crypto").randomUUID());
  isolated.setPermissionRequestHandler((_, __, respond) => respond(false));
  isolated.setPermissionCheckHandler(() => false);
  isolated.on("will-download", event => event.preventDefault());
  const pane = new WebContentsView({ webPreferences: {
    session: isolated, sandbox: true, contextIsolation: true, nodeIntegration: false,
    webSecurity: true, navigateOnDragDrop: false, disableDialogs: true,
  } });
  const web = pane.webContents;
  const state = { pane, close };
  isolated.webRequest.onBeforeRequest((details, done) => {
    const url = address(details.url);
    if (!state.job) return done({ cancel: !url && !/^(data|blob):/.test(details.url) });
    const local = details.url.startsWith("data:text/html;charset=utf-8,");
    const safe = url && state.job.origin === new URL(url).origin && details.method === "GET";
    done({ cancel: !(safe || local) });
  });
  const history = web.navigationHistory;
  const host = win.webContents;
  const update = (error = "") => {
    if (!host.isDestroyed() && !web.isDestroyed()) host.send("browser-state", {
      url: address(web.getURL()) || "", back: history.canGoBack(), forward: history.canGoForward(),
      loading: web.isLoading(), error,
    });
  };
  web.setWindowOpenHandler(() => ({ action: "deny" }));
  for (const name of ["will-navigate", "will-redirect"]) web.on(name, (event, url) => {
    if (!address(url)) { event.preventDefault(); update("Use apenas endereços HTTPS."); }
  });
  for (const name of ["did-start-loading", "did-stop-loading", "did-navigate", "did-navigate-in-page"])
    web.on(name, () => update());
  web.on("enter-html-full-screen", () => { if (!win.isDestroyed()) win.setFullScreen(false); });
  function close() {
    state.job?.controller.abort();
    if (!panes.delete(win)) return;
    win.off("closed", close);
    host.off("did-start-navigation", navigate);
    host.off("render-process-gone", close);
    if (!win.isDestroyed()) win.contentView.removeChildView(pane);
    if (!web.isDestroyed()) web.close();
    void isolated.clearStorageData().catch(() => {});
  };
  function navigate(_, details, inPlace, main) {
    if (typeof details === "object" ? details.isMainFrame && !details.isSameDocument : main && !inPlace) close();
  }
  win.once("closed", close);
  host.on("did-start-navigation", navigate);
  host.once("render-process-gone", close);
  win.contentView.addChildView(pane);
  panes.set(win, state);
  return panes.get(win);
}

async function command(win, action, value, infer) {
  const current = panes.get(win);
  if (action === "close") return current?.close();
  if (action === "layout") {
    const [width, height] = win.getContentSize();
    const zoom = win.webContents.getZoomFactor();
    const top = Math.ceil(value * zoom);
    if (!Number.isFinite(top) || top < 44 || top >= height) return current?.pane.setVisible(false);
    const { pane } = current || create(win);
    pane.setBounds({ x: 0, y: top, width, height: height - top });
    pane.setVisible(true);
    return;
  }
  if (!current) throw Error("Navegador fechado.");
  const web = current.pane.webContents;
  const history = web.navigationHistory;
  if (action === "stop") {
    current.job?.controller.abort();
    return;
  }
  if (current.job) throw Error("A navegação está em andamento.");
  if (action === "agent") {
    const { browse, review, display } = require("./navigation");
    const { task, session, mr } = value;
    if (!/^[a-z0-9_-]{1,100}$/i.test(session) || typeof task !== "string" || !task.trim() || task.length > 2000)
      throw Error("Selecione uma conversa e descreva a tarefa.");
    const url = address(web.getURL());
    if (!mr && (!url || web.isLoading())) throw Error("Abra uma página HTTPS primeiro.");
    const controller = new AbortController();
    const signal = controller.signal;
    const origin = mr ? null : new URL(url).origin;
    current.job = { controller, origin };
    const progress = message => {
      if (!signal.aborted && !win.isDestroyed()) win.webContents.send("browser-state", { progress: message });
    };
    const ask = async data => {
      signal.throwIfAborted();
      const result = await infer(session, { ...data, task });
      signal.throwIfAborted();
      return result;
    };
    signal.addEventListener("abort", () => {
      if (!web.isDestroyed()) web.stop();
      void infer(session, { mode: "stop" }).catch(() => {});
    }, { once: true });
    try {
      progress(mr ? "Consultando GitLab…" : "Lendo página…");
      const result = mr ? await review(web, mr, ask, progress, signal) : await browse(web, origin, ask, progress, signal);
      progress("Preparando análise…");
      const { report } = await ask({ mode: "report", pages: result.pages });
      const sources = result.pages.map((p, i) => (i + 1) + ". " + (p.source || p.title));
      const text = [report, result.revision || "", ...sources].join("\n");
      await display(web, "Resultado da navegação", text, signal);
      return { text, count: sources.length, revision: result.revision };
    } catch (error) {
      if (signal.aborted) throw Error("Navegação interrompida.");
      throw error;
    } finally { current.job = null; }
  }
  if (action === "open") {
    const url = address(value);
    if (!url) throw Error("Informe um endereço HTTPS válido, sem credenciais.");
    try { await web.loadURL(url); } catch (e) {
      if (e.code !== "ERR_ABORTED") throw Error("Não foi possível abrir esta página.");
    }
  } else if (action === "back" && history.canGoBack()) history.goBack();
  else if (action === "forward" && history.canGoForward()) history.goForward();
  else if (action === "reload") web.reload();
  else if (action === "read") {
    const url = address(web.getURL());
    if (!url || web.isLoading()) throw Error("Aguarde o carregamento da página.");
    const text = await web.executeJavaScriptInIsolatedWorld(1001, [{ code:
      "(window.getSelection().toString().trim() || document.body.innerText.trim()).slice(0, 12000)" }]);
    if (web.isDestroyed() || web.getURL() !== url || !text) throw Error("Selecione um texto e tente novamente.");
    return { origin: new URL(url).origin, text };
  }
}
module.exports = { command, address };
