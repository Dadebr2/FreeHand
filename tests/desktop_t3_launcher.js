const assert = require("node:assert/strict");
const { test } = require("node:test");
const { execFileSync, spawn, spawnSync } = require("node:child_process");
const { once } = require("node:events");
const fs = require("node:fs");
const path = require("node:path");
const { createInterface } = require("node:readline");

function fixture(t) {
  // TEMP can be a network share; Windows junctions require a local NTFS volume.
  const cwd = fs.mkdtempSync(path.join(__dirname, "Freehand T3 fixture "));
  const env = { ...process.env, HOME: cwd, USERPROFILE: cwd };
  delete env.FREEHAND_HOME;
  const children = [];
  t.after(async () => {
    for (const { child, closed } of children) { child.stdin.end(); child.kill(); await closed; }
    fs.rmSync(cwd, { recursive: true, force: true });
  });
  return { cwd, env, launch(exe, overrides) {
    const child = spawn(exe, [], { cwd, env: { ...env, ...overrides }, windowsHide: true });
    const lines = createInterface({ input: child.stdout });
    let diagnostics = "";
    child.stderr.setEncoding("utf8");
    child.stderr.on("data", (data) => { diagnostics += data; });
    const closed = once(child, "close");
    children.push({ child, closed });
    return { child, closed, lines, diagnostics: () => diagnostics };
  } };
}

test("hidden launcher preserves stdio, cwd, and profile and blocks upgrades while either of two ACP workers runs", {
  skip: process.platform !== "win32", timeout: 45000,
}, async (t) => {
  const { cwd, env, launch } = fixture(t);
  const csc = path.join(process.env.SystemRoot, "Microsoft.NET", "Framework64", "v4.0.30319", "csc.exe");
  const compile = (target, name, source) => {
    const file = path.join(cwd, name + ".cs"), exe = path.join(cwd, name + ".exe");
    fs.writeFileSync(file, source);
    execFileSync(csc, ["/nologo", "/target:" + target, "/platform:x64", "/out:" + exe, file], { windowsHide: true });
    return exe;
  };
  const code = fs.readFileSync(path.join(__dirname, "../desktop/build/freehand-acp.cs"), "utf8");
  const exe = compile("winexe", "freehand-acp", code.replace("Dadebr2.FreeHand.Acp.v1", path.basename(cwd)));
  compile("exe", "freehand",
    'using System; class FakeAcp { static int Main(string[] args) {'
    + 'if (args.Length != 1 || args[0] != "acp") return 2; Console.WriteLine(Environment.CurrentDirectory);'
    + 'Console.WriteLine(Environment.GetEnvironmentVariable("FREEHAND_HOME")); Console.Error.WriteLine("diagnostic");'
    + 'Console.OpenStandardInput().CopyTo(Console.OpenStandardOutput()); return 0; }}');
  const profile = path.join(cwd, ".freehand"), tools = path.join(cwd, ".t3", "tools");
  const link = path.join(tools, "freehand-native-profile");
  fs.mkdirSync(profile);
  fs.mkdirSync(tools, { recursive: true });
  fs.symlinkSync(profile, link, "junction");
  const idle = () => spawnSync(exe, ["--check-idle"], { env, windowsHide: true }).status;
  assert.equal(idle(), 0);

  const exchange = async (overrides, expectedProfile) => {
    const f = launch(exe, overrides);
    const received = [];
    const response = new Promise((resolve) => f.lines.on("line", (line) => {
      received.push(line);
      if (received.length === 3) resolve();
    }));
    f.child.stdin.write("café ✓\n");
    await Promise.race([response, f.closed]);
    assert.deepEqual(received, [cwd, expectedProfile, "café ✓"]);
    return f;
  };
  const a = await exchange({}, link);
  const b = await exchange({ FREEHAND_HOME: profile }, profile);
  assert.equal(idle(), 1);
  a.child.stdin.end();
  assert.deepEqual(await a.closed, [0, null]);
  assert.match(a.diagnostics(), /diagnostic/);
  assert.equal(idle(), 1);
  b.child.stdin.end();
  assert.deepEqual(await b.closed, [0, null]);
  assert.equal(idle(), 0);
});

test("bundled ACP negotiates version 1 and exits on EOF without a provider call", {
  skip: !process.env.FREEHAND_PACKAGED_ACP, timeout: 90000,
}, async (t) => {
  const { cwd, launch } = fixture(t);
  const f = launch(path.resolve(process.env.FREEHAND_PACKAGED_ACP), { FREEHAND_HOME: path.join(cwd, ".freehand") });
  const response = once(f.lines, "line");
  f.child.stdin.write(JSON.stringify({ jsonrpc: "2.0", id: 1, method: "initialize",
    params: { protocolVersion: 1, clientCapabilities: {} } }) + "\n");
  const [line] = await Promise.race([response, f.closed.then(() => assert.fail(f.diagnostics()))]);
  const reply = JSON.parse(line);
  assert.equal(reply.id, 1);
  assert.equal(reply.result.protocolVersion, 1);
  f.child.stdin.end();
  assert.deepEqual(await f.closed, [0, null]);
});
