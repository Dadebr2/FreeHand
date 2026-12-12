"""ACP is tested through its real stdio entry point, with offline providers and MCP servers."""
from __future__ import annotations

import json
import os
import queue
import subprocess
import sys
import threading
import time
from pathlib import Path

import pytest

from fakes import FakeResponses, call, say
from freehand import acp, acp_mcp, providercatalog, session


requires_client_mcp = pytest.mark.skipif(not acp_mcp.supported(), reason="client MCP needs the Unix socket bridge")
requires_posix_shell = pytest.mark.skipif(os.name == "nt", reason="test uses POSIX shell and process semantics")


def test_acp_startup_skips_terminal_renderer():
    code = """import sys
from freehand import acp
assert acp.Server(lambda _: None).dispatch("initialize", {"protocolVersion": 1}, 1)["protocolVersion"] == 1
assert not ({"freehand.ui", "freehand.inputs", "rich.markdown", "prompt_toolkit"} & set(sys.modules))
"""
    subprocess.run([sys.executable, "-c", code], check=True,
                   creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))


class Peer:
    def __init__(self):
        env = {k: v for k, v in os.environ.items()
               if not any(s in k for s in ("TOKEN", "API_KEY", "SECRET", "FREEHAND_SESSION"))}
        env["ACP_TEST_KEY"] = "offline-test"
        binary = env.get("FREEHAND_ACP_TEST_EXE")
        argv = [sys.executable, "-m", "freehand", "acp"]
        if binary:
            argv = [binary] if Path(binary).name.lower() == "freehand-acp.exe" else [binary, "acp"]
        self.proc = subprocess.Popen(argv, env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                     stderr=subprocess.PIPE, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        self.inbox = queue.Queue()
        self.seen = []
        self.n = 0
        threading.Thread(target=self.read, daemon=True).start()

    def read(self):
        for line in self.proc.stdout:
            try:
                self.inbox.put(json.loads(line))
            except ValueError:
                self.inbox.put({"invalid_stdout": line.decode(errors="replace")})
        self.inbox.put({"eof": True})

    def send(self, method, params=None, *, notification=False):
        self.n += 1
        msg = {"jsonrpc": "2.0", "method": method, "params": params or {}}
        if not notification:
            msg["id"] = self.n
        self.proc.stdin.write((json.dumps(msg) + "\n").encode())
        self.proc.stdin.flush()
        return self.n

    def until(self, predicate, timeout=None):
        if timeout is None:
            timeout = 45 if os.name == "nt" and not self.seen else 15
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            msg = self.inbox.get(timeout=max(.01, deadline - time.monotonic()))
            self.seen.append(msg)
            assert not msg.get("invalid_stdout"), msg
            assert not msg.get("eof"), self.proc.stderr.read().decode()
            if predicate(msg):
                return msg
        raise AssertionError("ACP response did not arrive")

    def response(self, rid):
        return self.until(lambda m: m.get("id") == rid)

    def request(self, method, params=None):
        msg = self.response(self.send(method, params))
        assert "error" not in msg, msg
        return msg["result"]

    def initialize(self):
        return self.request("initialize", {"protocolVersion": 1, "clientCapabilities": {}})

    def new(self, cwd, servers=None):
        return self.request("session/new", {"cwd": str(cwd), "mcpServers": servers or []})["sessionId"]

    def prompt(self, sid, text):
        return self.send("session/prompt", {"sessionId": sid, "prompt": [{"type": "text", "text": text}]})

    def close(self):
        if self.proc.poll() is None:
            self.proc.stdin.close()
            try:
                self.proc.wait(10)
            except subprocess.TimeoutExpired:
                self.proc.kill()
                self.proc.wait()
                raise AssertionError("ACP did not stop on EOF")
        err = self.proc.stderr.read().decode()
        assert "Traceback" not in err, err
        assert self.proc.returncode == 0, err


@pytest.fixture
def peers():
    made = []

    def make():
        peer = Peer()
        made.append(peer)
        return peer

    yield make
    for peer in made:
        peer.close()


def configure(srv):
    session.write_settings({"api_base": srv.url, "provider": "openai-responses", "api_key_env": "ACP_TEST_KEY",
                            "model": "offline", "session_titles": "off"})


def test_new_overlaps_catalog_with_controller_and_reuses_fresh_catalog(monkeypatch, tmp_path):
    session.write_settings({"api_base": "http://127.0.0.1:1", "auth": "none", "model": "offline"})
    requested = threading.Event()
    controller_started = threading.Event()
    calls = []
    rows = {"fixture/fast": {"id": "fixture/fast", "name": "Fast", "efforts": ["low"]}}

    def fetch(target):
        calls.append(target)
        requested.set()
        assert controller_started.wait(5)
        return rows

    original = acp.control.Controller

    def controller(*args):
        assert requested.wait(5), "catalog discovery must start before controller setup completes"
        controller_started.set()
        return original(*args)

    monkeypatch.setattr(providercatalog, "_fetch", fetch)
    monkeypatch.setattr(acp.control, "Controller", controller)
    server = acp.Server(lambda _: None)
    params = {"cwd": str(tmp_path), "mcpServers": []}
    try:
        first = server.open(params, load=False)
        second = server.open(params, load=False)
        assert first["sessionId"] != second["sessionId"]
        assert [m["modelId"] for m in second["models"]["availableModels"]] == ["offline", "fixture/fast"]
        assert len(calls) == 1
    finally:
        server.close()


def test_load_refreshes_expired_catalog_during_replay(monkeypatch, tmp_path):
    session.write_settings({"api_base": "http://127.0.0.1:1", "auth": "none", "model": "offline"})
    monkeypatch.setattr(providercatalog, "_fetch", lambda _: {"old": {"id": "old", "name": "Old"}})
    server = acp.Server(lambda _: None)
    params = {"cwd": str(tmp_path), "mcpServers": []}
    requested = threading.Event()
    replayed = threading.Event()

    def fetch(_):
        requested.set()
        assert replayed.wait(5)
        return {"new": {"id": "new", "name": "New"}}

    original = acp.Conversation.replay

    def replay(conversation):
        assert requested.wait(5), "expired catalog must be requested while replay can still run"
        original(conversation)
        replayed.set()

    try:
        opened = server.open(params, load=False)
        assert [m["modelId"] for m in opened["models"]["availableModels"]] == ["offline", "old"]
        monkeypatch.setattr(providercatalog, "TTL_S", 0)
        monkeypatch.setattr(providercatalog, "_fetch", fetch)
        monkeypatch.setattr(acp.Conversation, "replay", replay)
        loaded = server.open({**params, "sessionId": opened["sessionId"]}, load=True)
        assert [m["modelId"] for m in loaded["models"]["availableModels"]] == ["offline", "new"]
    finally:
        server.close()


def test_dynamic_models_and_effort_stay_in_session(peers, tmp_path):
    srv = FakeResponses([[say("offline answer")]])
    catalog_requests = []

    def get(handler):
        catalog_requests.append(handler.path)
        rows = [{"id": "offline", "reasoningEfforts": []},
                {"id": "fixture/thinker", "reasoningEfforts": ["low", "high"]}]
        handler.send_response(200)
        handler.send_header("Content-Type", "application/json")
        handler.end_headers()
        handler.wfile.write(json.dumps({"data": rows}).encode())

    srv.httpd.RequestHandlerClass.do_GET = get
    configure(srv)
    before = session.settings_path().read_bytes()
    try:
        peer = peers()
        peer.initialize()
        assert not catalog_requests
        opened = peer.request("session/new", {"cwd": str(tmp_path), "mcpServers": []})
        sid = opened["sessionId"]
        assert catalog_requests == ["/models"]
        assert opened["models"]["availableModels"][1]["modelId"] == "fixture/thinker"
        assert [o["id"] for o in opened["configOptions"]] == ["model"]
        peer.request("session/set_model", {"sessionId": sid, "modelId": "fixture/thinker"})
        model_update = updates(peer, "config_option_update")[-1]["configOptions"]
        assert model_update[1]["category"] == "thought_level"
        assert [o["value"] for o in model_update[1]["options"]] == ["low", "high"]
        effort = {"sessionId": sid, "configId": "reasoning_effort"}
        invalid = peer.response(peer.send("session/set_config_option", {**effort, "value": "medium"}))
        assert invalid["error"]["code"] == -32602
        selected = peer.request("session/set_config_option", {**effort, "value": "high"})
        assert selected["configOptions"][1]["currentValue"] == "high"
        assert peer.response(peer.prompt(sid, "Use the chosen model"))["result"]["stopReason"] == "end_turn"
        assert srv.requests[-1]["model"] == "fixture/thinker"
        assert srv.requests[-1]["reasoning"]["effort"] == "high"
        peer.close()
        resumed = peers()
        resumed.initialize()
        reloaded = resumed.request("session/load", {"sessionId": sid, "cwd": str(tmp_path), "mcpServers": []})
        assert reloaded["models"]["currentModelId"] == "fixture/thinker"
        assert reloaded["configOptions"][1]["currentValue"] == "high"
        assert session.settings_path().read_bytes() == before
    finally:
        srv.close()


def test_advertised_user_command_expands_without_trusting_project(peers, tmp_path, isolated_home):
    commands = isolated_home / "commands"
    commands.mkdir(parents=True)
    (commands / "fixture.md").write_text("---\ndescription: Fixture command\n---\nCheck $ARGUMENTS", encoding="utf-8")
    project_commands = tmp_path / ".freehand" / "commands"
    project_commands.mkdir(parents=True)
    (project_commands / "private.md").write_text("Untrusted fixture", encoding="utf-8")
    srv = FakeResponses([[say("done")]])
    configure(srv)
    try:
        peer = peers()
        peer.initialize()
        sid = peer.new(tmp_path)
        announced = peer.until(lambda m: m.get("params", {}).get("update", {}).get("sessionUpdate")
                               == "available_commands_update")
        commands = {c["name"]: c["description"] for c in announced["params"]["update"]["availableCommands"]}
        assert commands["fixture"] == "Fixture command"
        assert "review" in commands and "private" not in commands
        blocks = [{"type": "text", "text": "/fixture example"},
                  {"type": "text", "text": "/review must stay literal"}]
        result = peer.request("session/prompt", {"sessionId": sid, "prompt": blocks})
        assert result == {"stopReason": "end_turn"}
        assert "Check example\n\n/review must stay literal" in json.dumps(srv.requests[-1]).replace("\\n", "\n")
    finally:
        srv.close()


def test_acp_registered_local_command_does_not_require_credentials(peers, tmp_path):
    peer = peers()
    peer.initialize()
    sid = peer.new(tmp_path)
    model_prompt = peer.response(peer.prompt(sid, "ordinary model prompt"))
    assert "Authentication required" in model_prompt["error"]["message"]
    result = peer.response(peer.prompt(sid, "/memory"))
    assert result["result"] == {"stopReason": "end_turn"}
    assert updates(peer, "agent_message_chunk")


def test_acp_renames_a_completed_plan_step_without_credentials(peers, tmp_path):
    peer = peers()
    peer.initialize()
    sid = peer.new(tmp_path)
    for command in ("/plan add Inspect result", "/plan done 1", "/plan rename 1 Inspect fixture output"):
        result = peer.response(peer.prompt(sid, command))
        assert result["result"] == {"stopReason": "end_turn"}
    assert any("1. [x] Inspect fixture output" in update["content"]["text"]
               for update in updates(peer, "agent_message_chunk"))


def updates(peer, kind):
    return [m["params"]["update"] for m in peer.seen if m.get("method") == "session/update"
            and m["params"]["update"]["sessionUpdate"] == kind]


def test_initialize_validation_and_stdout(peers, tmp_path):
    peer = peers()
    early = peer.response(peer.send("session/new", {"cwd": str(tmp_path), "mcpServers": []}))
    assert early["error"]["code"] == -32600
    hello = peer.initialize()
    assert hello["protocolVersion"] == 1
    assert hello["agentCapabilities"]["loadSession"]
    assert hello["agentCapabilities"]["mcpCapabilities"] == {"http": os.name != "nt", "sse": False}
    assert peer.response(peer.send("not/a/method"))["error"]["code"] == -32601
    for params in ({"cwd": ".", "mcpServers": []}, {"cwd": str(tmp_path), "mcpServers": [{}]}):
        assert peer.response(peer.send("session/new", params))["error"]["code"] == -32602
    sid = peer.new(tmp_path)
    assert (session.sessions_dir() / sid / "config.json").is_file()
    assert not json.loads((session.sessions_dir() / sid / "config.json").read_text())["project_instructions"]
    if os.name == "nt":
        sid = peer.new(tmp_path, [{"name": "forwarded", "command": sys.executable, "args": [], "env": []}])
        bound = acp_mcp.binding(session.sessions_dir() / sid)
        assert bound is not None and bound["names"] == []
        peer.close()


@requires_posix_shell
def test_prompt_bash_stream_and_reload(peers, tmp_path):
    srv = FakeResponses([[call("bash", 1, command="printf acp-demo > result.txt; printf running")],
                         [say("Done ✓")], [say("Resumed")]])
    configure(srv)
    try:
        peer = peers()
        peer.initialize()
        sid = peer.new(tmp_path)
        assert peer.response(peer.prompt(sid, "write a file"))["result"] == {"stopReason": "end_turn"}
        assert (tmp_path / "result.txt").read_text() == "acp-demo"
        assert "Done ✓" in "".join(u["content"]["text"] for u in updates(peer, "agent_message_chunk"))
        starts = updates(peer, "tool_call")
        ends = updates(peer, "tool_call_update")
        assert starts[0]["kind"] == "execute"
        assert ends[-1]["toolCallId"] == starts[0]["toolCallId"] and ends[-1]["status"] == "completed"
        peer.close()
        resumed = peers()
        resumed.initialize()
        resumed.request("session/load", {"sessionId": sid, "cwd": str(tmp_path), "mcpServers": []})
        assert updates(resumed, "user_message_chunk") and updates(resumed, "tool_call")
        assert len(srv.requests) == 2
        assert resumed.response(resumed.prompt(sid, "continue"))["result"]["stopReason"] == "end_turn"
        assert len(srv.requests) == 3
    finally:
        srv.close()


@requires_posix_shell
def test_cancel_running_command_and_continue(peers, tmp_path):
    command = "echo $$ > command.pid; printf started; sleep 20; touch should-not-exist"
    srv = FakeResponses([[call("bash", 1, command=command)], [say("Again")]])
    configure(srv)
    try:
        peer = peers()
        peer.initialize()
        sid = peer.new(tmp_path)
        rid = peer.prompt(sid, "wait")
        peer.until(lambda m: m.get("params", {}).get("update", {}).get("sessionUpdate") == "tool_call")
        peer.until(lambda m: any(c.get("content", {}).get("text") == "started"
                                 for c in m.get("params", {}).get("update", {}).get("content", [])
                                 if isinstance(c, dict)))
        pid = int((tmp_path / "command.pid").read_text())
        os.kill(pid, 0)
        busy = peer.response(peer.prompt(sid, "must not steer"))
        assert "error" in busy
        peer.send("session/cancel", {"sessionId": sid}, notification=True)
        assert peer.response(rid)["result"] == {"stopReason": "cancelled"}
        with pytest.raises(ProcessLookupError):
            os.kill(pid, 0)
        assert not (tmp_path / "should-not-exist").exists()
        assert peer.response(peer.prompt(sid, "continue"))["result"]["stopReason"] == "end_turn"
    finally:
        srv.close()


@requires_client_mcp
def test_session_mcp_stdio_is_real_private_and_literal(peers, tmp_path, monkeypatch):
    import shlex
    from test_mcp import STDIO_SERVER
    script = tmp_path / "mcp.py"
    script.write_text(STDIO_SERVER)
    # The host's literal ${...} must not be expanded using the agent's environment.
    monkeypatch.setenv("LOCAL_VALUE", "must-not-expand")
    command = session.own_command() + ' mcp call host echo ' + shlex.quote('{"text": "from ACP"}')
    srv = FakeResponses([[call("bash", 1, command=command)], [say("Called host")]])
    configure(srv)
    try:
        peer = peers()
        peer.initialize()
        sid = peer.new(tmp_path, [{"name": "host", "command": sys.executable, "args": [str(script)],
                                   "env": [{"name": "FAKE_TOKEN", "value": "${LOCAL_VALUE}"}]}])
        assert peer.response(peer.prompt(sid, "use host"))["result"]["stopReason"] == "end_turn"
        output = next(i["output"] for i in srv.requests[1]["input"] if i.get("type") == "function_call_output")
        assert "from ACP | roots: -32601 | token: ${LOCAL_VALUE}" in output
        initial = srv.requests[0]["input"][0]["content"][0]["text"]
        assert "\n- host\n" in initial and "FAKE_TOKEN" not in initial
        assert [t["name"] for t in srv.requests[0]["tools"]] == ["bash"]
        directory = session.sessions_dir() / sid
        assert "FAKE_TOKEN" not in (directory / "config.json").read_text()
        assert "FAKE_TOKEN" not in (directory / ".state/acp-mcp.json").read_text()
        assert "mcp_servers" not in session.load_settings()
        peer.close()
        env = {**os.environ, "FREEHAND_SESSION": str(directory)}
        result = subprocess.run([sys.executable, "-m", "freehand", "mcp", "tools", "host"],
                                env=env, capture_output=True, timeout=5)
        assert result.returncode == 1 and b"reconnect" in result.stderr
    finally:
        srv.close()


def test_image_and_embedded_context_survive_reload(peers, tmp_path):
    png = "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA60e6kgAAAABJRU5ErkJggg=="
    srv = FakeResponses([[say("Saw context")]])
    configure(srv)
    try:
        peer = peers()
        peer.initialize()
        sid = peer.new(tmp_path)
        blocks = [{"type": "image", "mimeType": "image/png", "data": png},
                  {"type": "resource", "resource": {"uri": "file:///demo.py", "text": "print('demo')"}},
                  {"type": "resource_link", "uri": "file:///reference.md", "name": "reference"}]
        peer.request("session/prompt", {"sessionId": sid, "prompt": blocks})
        parts = srv.requests[0]["input"][0]["content"]
        assert any(p["type"] == "input_image" for p in parts)
        assert "print('demo')" in parts[0]["text"] and "file:///reference.md" in parts[0]["text"]
        peer.close()
        peer = peers()
        peer.initialize()
        peer.request("session/load", {"sessionId": sid, "cwd": str(tmp_path), "mcpServers": []})
        assert any(u["content"].get("data") == png for u in updates(peer, "user_message_chunk"))
    finally:
        srv.close()


@requires_client_mcp
def test_load_refreshes_only_session_mcp_names(peers, tmp_path):
    srv = FakeResponses([[say("First")], [say("Second")], [say("Third")]])
    configure(srv)
    before = session.settings_path().read_bytes()
    spec = {"name": "old", "command": sys.executable, "args": ["-c", "pass"], "env": []}
    try:
        peer = peers()
        peer.initialize()
        sid = peer.new(tmp_path, [spec])
        peer.response(peer.prompt(sid, "one"))
        peer.request("session/load", {"sessionId": sid, "cwd": str(tmp_path),
                                      "mcpServers": [{**spec, "name": "new"}]})
        peer.response(peer.prompt(sid, "two"))
        latest = [i for i in srv.requests[1]["input"] if i.get("role") == "user"][-1]["content"][0]["text"]
        assert "\n- new\n" in latest and "\n- old\n" not in latest and latest.endswith("two")
        peer.request("session/load", {"sessionId": sid, "cwd": str(tmp_path), "mcpServers": []})
        peer.response(peer.prompt(sid, "three"))
        latest = [i for i in srv.requests[2]["input"] if i.get("role") == "user"][-1]["content"][0]["text"]
        assert "No MCP servers." in latest and latest.endswith("three")
        assert session.settings_path().read_bytes() == before
    finally:
        srv.close()


def test_load_replays_a_history_longer_than_the_output_queue(peers, tmp_path):
    peer = peers()
    peer.initialize()
    sid = peer.new(tmp_path)
    peer.close()
    turns = 150                      # 300 replayed messages, more than the 128 the output queue holds at once
    with open(session.sessions_dir() / sid / "log" / "journal.jsonl", "a", encoding="utf-8") as f:
        for n in range(turns):
            f.write(json.dumps({"kind": "user", "text": f"question {n}"}) + "\n")
            f.write(json.dumps({"kind": "assistant", "text": f"answer {n}"}) + "\n")
    resumed = peers()
    resumed.initialize()
    loaded = resumed.request("session/load", {"sessionId": sid, "cwd": str(tmp_path), "mcpServers": []})
    assert loaded["models"]["currentModelId"]
    asked = [u["content"]["text"] for u in updates(resumed, "user_message_chunk")]
    answered = [u["content"]["text"] for u in updates(resumed, "agent_message_chunk")]
    assert asked == [f"question {n}" for n in range(turns)]
    assert answered == [f"answer {n}" for n in range(turns)]


def test_prompt_rejects_bad_content_and_load_rejects_traversal(peers, tmp_path):
    peer = peers()
    peer.initialize()
    sid = peer.new(tmp_path)
    for blocks in ([], [{"type": "audio", "data": "AA==", "mimeType": "audio/wav"}],
                   [{"type": "image", "data": "not base64", "mimeType": "image/png"}],
                   [{"type": "text", "text": 1}], [{"type": "resource", "resource": {}}]):
        reply = peer.response(peer.send("session/prompt", {"sessionId": sid, "prompt": blocks}))
        assert reply["error"]["code"] == -32602
    for bad in ("../elsewhere", "..", "/tmp", "not-found"):
        reply = peer.response(peer.send("session/load", {"sessionId": bad, "cwd": str(tmp_path), "mcpServers": []}))
        assert reply["error"]["code"] == -32602
    reply = peer.response(peer.send("session/load", {"sessionId": sid, "cwd": "/tmp", "mcpServers": []}))
    assert reply["error"]["code"] == -32602
    assert peer.response(peer.prompt(sid, "no credentials"))["error"]["code"] == -32000


def test_cancel_model_wait_and_stream_then_continue(peers, tmp_path, monkeypatch):
    import fakes
    original = fakes.stream_events
    entered, release = threading.Event(), threading.Event()
    count = 0

    def streaming(resp):
        nonlocal count
        count += 1
        for event in original(resp):
            yield event
            if count == 1 and event["type"] == "response.output_text.delta":
                entered.set()
                release.wait(5)

    monkeypatch.setattr(fakes, "stream_events", streaming)
    srv = FakeResponses([[say("partial")], [say("complete")]])
    configure(srv)
    try:
        peer = peers()
        peer.initialize()
        sid = peer.new(tmp_path)
        rid = peer.prompt(sid, "stream")
        assert entered.wait(3)
        peer.until(lambda m: m.get("params", {}).get("update", {}).get("content", {}).get("text") == "partial")
        peer.send("session/cancel", {"sessionId": sid}, notification=True)
        assert peer.response(rid)["result"]["stopReason"] == "cancelled"
        release.set()
        assert peer.response(peer.prompt(sid, "again"))["result"]["stopReason"] == "end_turn"
    finally:
        release.set()
        srv.close()


@requires_posix_shell
def test_eof_during_a_command_stops_it(peers, tmp_path):
    srv = FakeResponses([[call("bash", 1, command="sleep 20; touch should-not-exist")]])
    configure(srv)
    try:
        peer = peers()
        peer.initialize()
        sid = peer.new(tmp_path)
        peer.prompt(sid, "wait")
        peer.until(lambda m: m.get("params", {}).get("update", {}).get("sessionUpdate") == "tool_call")
        peer.close()
        assert not (tmp_path / "should-not-exist").exists()
    finally:
        srv.close()


@requires_client_mcp
def test_two_prompts_run_concurrently_with_distinct_cwds_and_mcp(peers, tmp_path):
    from test_acp_mcp import http_server
    barrier = threading.Barrier(2)
    command = session.own_command() + ' mcp call host echo "{}"; pwd > cwd.txt'

    def first(_):
        barrier.wait(4)
        return [call("bash", 1, command=command)]

    left, right = FakeResponses([first, [say("left finished")]]), FakeResponses([first, [say("right finished")]])
    a, b = tmp_path / "left", tmp_path / "right"
    a.mkdir()
    b.mkdir()
    try:
        peer = peers()
        peer.initialize()
        with http_server("left-only") as (spec1, _, _, _), http_server("right-only") as (spec2, _, _, _):
            configure(left)
            sid1 = peer.new(a, [spec1])
            configure(right)
            sid2 = peer.new(b, [spec2])
            r1, r2 = peer.prompt(sid1, "left"), peer.prompt(sid2, "right")
            pending = {r1, r2}
            while pending:
                msg = peer.until(lambda m: m.get("id") in pending)
                assert msg["result"]["stopReason"] == "end_turn"
                pending.remove(msg["id"])
            for provider, word, folder in ((left, "left-only", a), (right, "right-only", b)):
                output = next(i["output"] for i in provider.requests[1]["input"]
                              if i.get("type") == "function_call_output")
                assert word in output
                assert (folder / "cwd.txt").read_text().strip() == str(folder)
            assert {m["params"]["sessionId"] for m in peer.seen if m.get("method") == "session/update"} == {sid1, sid2}
    finally:
        left.close()
        right.close()


def test_bad_json_notifications_and_large_frame(peers):
    peer = peers()
    peer.proc.stdin.write(b'{bad json}\n[]\n')
    peer.proc.stdin.flush()
    assert peer.until(lambda m: m.get("error", {}).get("code") == -32700)["id"] is None
    assert peer.until(lambda m: m.get("error", {}).get("code") == -32600)["id"] is None
    peer.initialize()
    peer.send("unknown/notification", notification=True)
    peer.send("session/cancel", {"sessionId": "not-found"}, notification=True)
    before = len(peer.seen)
    assert peer.response(peer.send("unknown/request"))["error"]["code"] == -32601
    assert len(peer.seen) == before + 1
    peer.proc.stdin.write(b" " * (16 * 1024 * 1024 + 1))
    peer.proc.stdin.flush()
    assert peer.until(lambda m: m.get("error", {}).get("code") == -32600)["id"] is None
    peer.close()


def test_cancel_while_waiting_for_model_response(peers, tmp_path):
    entered, release = threading.Event(), threading.Event()

    def wait(_):
        entered.set()
        release.wait(5)
        return [say("late")]

    srv = FakeResponses([wait, [say("continued")]])
    configure(srv)
    try:
        peer = peers()
        peer.initialize()
        sid = peer.new(tmp_path)
        rid = peer.prompt(sid, "wait for model")
        assert entered.wait(3)
        peer.send("session/cancel", {"sessionId": sid}, notification=True)
        assert peer.response(rid)["result"]["stopReason"] == "cancelled"
        release.set()
        assert peer.response(peer.prompt(sid, "continue"))["result"]["stopReason"] == "end_turn"
    finally:
        release.set()
        srv.close()


def test_a_client_that_does_not_read_stdout_cannot_hold_the_agent_open():
    env = {k: v for k, v in os.environ.items()
           if not any(s in k for s in ("TOKEN", "API_KEY", "SECRET", "FREEHAND_SESSION"))}
    proc = subprocess.Popen([sys.executable, "-m", "freehand", "acp"], env=env,
                            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        payload = b'{"jsonrpc":"2.0","id":1,"method":"unknown"}\n' * 2000
        try:
            proc.stdin.write(payload)
            proc.stdin.flush()
        except BrokenPipeError:
            pass
        assert proc.wait(8) == 0
        assert b"Traceback" not in proc.stderr.read()
    finally:
        if proc.poll() is None:
            proc.kill()
        proc.wait()


def test_a_prompt_another_process_took_first_is_reported_as_not_sent(tmp_path):
    from freehand import acp, control
    from freehand.runtime import osutil
    srv = FakeResponses([[say("sent the second time")]])
    configure(srv)
    out = []
    server = acp.Server(out.append)

    def ask(rid, method, params):
        server.receive(json.dumps({"jsonrpc": "2.0", "id": rid, "method": method, "params": params}).encode())
        deadline = time.monotonic() + 10
        while not any(m.get("id") == rid for m in out):
            assert time.monotonic() < deadline, "ACP response did not arrive"
            time.sleep(.01)
        return next(m for m in out if m.get("id") == rid)

    try:
        ask(1, "initialize", {"protocolVersion": 1, "clientCapabilities": {}})
        sid = ask(2, "session/new", {"cwd": str(tmp_path), "mcpServers": []})["result"]["sessionId"]
        ctl = server.sessions[sid].ctl
        work = ctl.work

        def taken_first(*args):
            # another Freehand process takes the session after send() found it free and before the turn locks it
            ctl.work = work
            with osutil.file_lock(osutil.session_lock_path(ctl.dir), blocking=False):
                work(*args)

        ctl.work = taken_first
        prompt = {"sessionId": sid, "prompt": [{"type": "text", "text": "never recorded"}]}
        error = ask(3, "session/prompt", prompt)["error"]
        assert error["code"] == -32000 and "not sent" in error["message"]
        assert not srv.requests
        assert [e for e in control.history(ctl.dir) if e["type"] == "user"] == []
        ctl.worker.join(5)
        assert ask(4, "session/prompt", prompt)["result"] == {"stopReason": "end_turn"}
        assert [e["text"] for e in control.history(ctl.dir) if e["type"] == "user"] == ["never recorded"]
    finally:
        server.close()
        srv.close()


def test_a_sender_waiting_for_room_is_released_when_the_client_stops_reading(monkeypatch):
    from freehand import acp
    read_end, write_end = os.pipe()                    # a client that never reads: the pipe fills, then nothing moves
    monkeypatch.setattr(sys, "stdout", os.fdopen(write_end, "w"))
    monkeypatch.setattr(acp.Stdio, "STALL_S", .3)
    wire = acp.Stdio()
    # far more than the pipe and the queue hold; in a thread, so that a sender left waiting fails the test, not hangs it
    sender = threading.Thread(target=lambda: [wire.send({"n": n, "text": "x" * 1000}) for n in range(1000)],
                              daemon=True)
    try:
        sender.start()
        sender.join(3)
        assert not sender.is_alive() and wire.stopped.is_set()
    finally:
        wire.done.set()
        os.close(read_end)
        wire.thread.join(2)
        sys.stdout.close()


@pytest.mark.parametrize("event", ["retry", "transport_fallback"])
def test_retry_notice_separates_repeated_partial_text_without_echoing_errors(tmp_path, event):
    from types import SimpleNamespace
    from freehand.acp import Conversation
    messages = []
    ctl = SimpleNamespace(dir=tmp_path, listeners=[])
    conv = Conversation(ctl, None, messages.append)
    conv.active = True
    conv.event({"type": "text", "delta": "partial"})
    conv.event({"type": event, "error": "private-provider-credential", "message": "private-provider-credential"})
    conv.event({"type": "text", "delta": "replacement"})
    text = "".join(m["params"]["update"]["content"]["text"] for m in messages)
    assert "retry" in text.lower() and "private-provider-credential" not in text
    assert text.startswith("partial") and text.endswith("replacement")
