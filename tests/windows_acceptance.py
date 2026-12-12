"""Run the built desktop and packaged ACP launcher with synthetic data and no remote provider."""
from __future__ import annotations

import json
import os
from pathlib import Path
import queue
import subprocess
import sys
import threading
import time


def check_acp(launcher, env, project, version):
    with subprocess.Popen([str(launcher)], cwd=project, env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          creationflags=subprocess.CREATE_NO_WINDOW) as child:
        lines = queue.Queue()

        def read():
            for raw in child.stdout:
                lines.put(raw)
            lines.put(None)

        threading.Thread(target=read, daemon=True).start()
        requests = 0

        def rpc(method, **params):
            nonlocal requests
            requests += 1
            text = []
            frame = {"jsonrpc": "2.0", "id": requests, "method": method, "params": params}
            child.stdin.write((json.dumps(frame) + "\n").encode())
            child.stdin.flush()
            deadline = time.monotonic() + 90
            while True:
                raw = lines.get(timeout=max(0, deadline - time.monotonic()))
                assert raw, f"ACP stopped during {method}"
                message = json.loads(raw)
                if "id" in message:
                    assert message["id"] == requests and "result" in message, method
                    return message["result"], "".join(text)
                change = message.get("params", {}).get("update", {})
                if change.get("sessionUpdate") == "agent_message_chunk":
                    text.append(change["content"]["text"])

        try:
            hello, _ = rpc("initialize", protocolVersion=1, clientCapabilities={})
            assert hello["agentInfo"]["version"] == version
            opened, _ = rpc("session/new", cwd=str(project), mcpServers=[])
            assert opened["models"]["currentModelId"] == "offline-model"

            def local(command):
                reply, text = rpc("session/prompt", sessionId=opened["sessionId"],
                                  prompt=[{"type": "text", "text": command}])
                assert reply["stopReason"] == "end_turn" and text.strip(), command
                assert "Command failed" not in text, command
                return text

            assert json.loads(local("/extensions list"))["skills"] == []
            assert json.loads(local("/memories overview"))["settings"]["learning"] is False
            local("/remember --session Private fixture")
            assert json.loads(local("/memories overview"))["notes"][0]["scope"] == "session"
            assert "connections" in json.loads(local("/model-lab overview"))
            assert json.loads(local("/swarm list")) == []
            assert "Check the build" in local("/plan add Check the build")
            assert "Check the build" in local("/plan status")
            assert "No goal" in local("/goal status")
            assert "No schedules." in local("/automate status")
            preview = local("/automate preview daily 08:30 --tz America/Sao_Paulo -- A fictional sample")
            assert "/automate confirm" in preview
            assert "No schedules." in local("/automate status")
            state = json.loads((Path(env["FREEHAND_HOME"]) / "schedules.json").read_text(encoding="utf-8"))
            assert not state["jobs"] and len(state["previews"]) == 1
            assert "Browser page cleared." in local("/browser clear")
            assert "/research" in local("/research")
        finally:
            child.stdin.close()
            try:
                child.wait(timeout=15)
            except subprocess.TimeoutExpired:
                child.kill()
        assert child.returncode == 0, "Packaged ACP failed during shutdown"


def main():
    desktop = Path(sys.argv[1]).resolve(strict=True)
    home = Path(os.environ["FREEHAND_HOME"])
    assert home.is_absolute() and home.name == "freehand-package-smoke"
    home.mkdir(parents=True, exist_ok=True)
    project = home.parent / "freehand-package-fixture"
    project.mkdir(exist_ok=True)
    settings = {"provider": "openai-responses", "api_base": "http://127.0.0.1:1/v1", "auth": "none",
                "model": "offline-model", "projects": {str(project): "trusted"}, "auto_titles": False}
    with (home / "config.json").open("x", encoding="utf-8") as out:
        json.dump(settings, out)
    env = dict(os.environ, FREEHAND_WEB_IDLE_S="30", USERPROFILE=str(project), HOME=str(project))
    check_acp(desktop / "resources/freehand/freehand-acp.exe", env, project, os.environ["VERSION"])
    print("Packaged ACP local actions passed", flush=True)
    proof = home / "smoke.png"
    env.update(FREEHAND_DESKTOP_SMOKE="1", FREEHAND_DESKTOP_SMOKE_HOLD="0", FREEHAND_DESKTOP_SHOT=str(proof))
    subprocess.run([str(desktop / "Freehand Community.exe"), "--disable-gpu"], env=env, cwd=project,
                   check=True, timeout=230, creationflags=subprocess.CREATE_NO_WINDOW)
    assert proof.read_bytes().startswith(b"\x89PNG"), "No packaged renderer frame"
    print("Packaged Electron and local service passed")


if __name__ == "__main__":
    main()
