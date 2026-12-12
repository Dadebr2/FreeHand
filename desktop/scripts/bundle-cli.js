// Build the self-contained CLI on each target OS/architecture without copying user settings or credentials.
const { execFileSync } = require("node:child_process");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");

const root = path.resolve(__dirname, "..", "..");
const uv = process.platform === "win32" ? "uv.exe" : "uv";
const args = [
  "run", "--with", "pyinstaller", "pyinstaller", "--noconfirm", "--clean", "--onedir", "--name", "freehand",
  "--distpath", "desktop/runtime", "--workpath", "desktop/.pyinstaller", "--specpath", "desktop/.pyinstaller",
  "--collect-all", "freehand", "--collect-all", "anthropic", "--collect-all", "prompt_toolkit", "--collect-all", "rich",
  "--collect-all", "httpx2", ...(process.platform === "win32" ? ["--collect-data", "tzdata"] : []),
  "--hidden-import", "freehand.terminal_child", "--hidden-import", "freehand.winpty",
  "--hidden-import", "freehand.__main__", "desktop/bundle_entry.py",
];
execFileSync(uv, args, { cwd: root, stdio: "inherit" });

const tmpHome = fs.mkdtempSync(path.join(os.tmpdir(), "freehand-bundle-"));
try {
  const binary = path.join(root, "desktop", "runtime", "freehand",
    process.platform === "win32" ? "freehand.exe" : "freehand");
  execFileSync(binary, ["--version"], { cwd: root, env: { ...process.env, FREEHAND_HOME: tmpHome }, stdio: "inherit" });
  if (process.platform === "win32") {
    const csc = path.join(process.env.SystemRoot, "Microsoft.NET", "Framework64", "v4.0.30319", "csc.exe");
    execFileSync(csc, ["/nologo", "/target:winexe", "/platform:x64", "/optimize+",
      "/out:" + path.join(path.dirname(binary), "freehand-acp.exe"),
      path.join(root, "desktop", "build", "freehand-acp.cs")], { stdio: "inherit", windowsHide: true });
  }
} finally {
  fs.rmSync(tmpHome, { recursive: true, force: true });
}
