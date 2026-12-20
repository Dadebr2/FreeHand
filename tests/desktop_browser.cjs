"use strict";
const { app, BrowserWindow } = require("electron");
const assert = require("node:assert/strict");
const { command, address } = require("../desktop/browser");
app.whenReady().then(async () => {
  const win = new BrowserWindow({ show: false });
  await win.loadURL("about:blank");
  await command(win, "layout", 90);
  const web = win.contentView.children.at(-1).webContents;
  assert.notEqual(web.session, win.webContents.session);
  web.session.protocol.handle("https", () => new Response("<h1>Example</h1><p>Second line</p>", {
    headers: { "Content-Type": "text/html" },
  }));
  assert.equal(address("file:///x"), null);
  await assert.rejects(command(win, "open", "http://localhost"));
  await command(win, "open", "https://example.invalid/");
  if (web.isLoading()) await require("node:events").once(web, "did-stop-loading");
  assert.equal(web.getURL(), "https://example.invalid/");
  const page = await command(win, "read");
  assert.ok(page.text.includes("Second line"));
  assert.equal(await web.executeJavaScript("typeof window.freehandDesktop"), "undefined");
  await web.executeJavaScript("const r=document.createRange();r.selectNodeContents(document.querySelector('h1'));getSelection().addRange(r)");
  assert.equal((await command(win, "read")).text, "Example");
  let calls = 0;
  const result = await command(win, "agent", { task: "Extract text", session: "test" }, async (_, data) => {
    assert.equal(data.mode, "report");
    assert.ok(data.pages[0].text.includes("Second line"));
    calls++;
    return { report: "Sample report" };
  });
  assert.equal(calls, 1);
  assert.equal(result.count, 1);
  assert.match(result.text, /Sample report/);
  await command(win, "close");
  assert.equal(win.contentView.children.length, 0);
  console.log("BROWSER PASS");
  app.exit(0);
}).catch(e => { console.error(e); app.exit(1); });
