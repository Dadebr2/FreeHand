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
  isolated.webRequest.onBeforeRequest((details, done) => {
    done({ cancel: !address(details.url) && !/^(data|blob):/.test(details.url) });
  });
  const pane = new WebContentsView({ webPreferences: {
    session: isolated, sandbox: true, contextIsolation: true, nodeIntegration: false,
    webSecurity: true, navigateOnDragDrop: false, disableDialogs: true,
  } });
  const web = pane.webContents;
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
  const close = () => {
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
  panes.set(win, { pane, close });
  return panes.get(win);
}

async function command(win, action, value) {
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
