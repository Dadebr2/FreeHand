import asyncio
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, replace
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import threading

import pytest

from freehand import schedules, schedules_model
from freehand.runtime import providers
from freehand.schedules import Binding, BindingChanged, Run, ScheduleError, Schedules
from freehand.schedules_model import ModelDispatch, Target
from freehand.schedules_time import calendar_at, iso, rule, timestamp, zone


@dataclass
class Clock:
    value: datetime = datetime(2030, 1, 7, 9, tzinfo=timezone.utc)

    def __call__(self):
        return self.value

    def advance(self, **kwargs):
        self.value += timedelta(**kwargs)


@pytest.fixture
def service(tmp_path):
    return Fixture(tmp_path)


class Fixture:
    def __init__(self, path):
        self.profile = path / "profile"
        self.cwd = path / "project"
        self.cwd.mkdir()
        self.clock = Clock()
        self.binding = Binding("fake", "fake", "https://model.invalid/v1", "config-a")
        self.trusted = True
        self.calls = []
        self.service = self.open()

    def resolve(self, _):
        if not self.trusted:
            raise BindingChanged("Trust was removed.")
        return self.binding

    def dispatch(self, run):
        self.calls.append(run)
        return "A scheduled result."

    def open(self, dispatch=None):
        return Schedules(self.profile, self.resolve, dispatch or self.dispatch, clock=self.clock)

    def command(self, command):
        return self.service.command(command, self.cwd)

    def preview(self, spec="every 5m", prompt="Write a short fictional riddle."):
        reply = self.command(f"/automate preview {spec} -- {prompt}")
        return reply, reply.split("/automate confirm ")[-1].split()[0]

    def enable(self, spec="every 5m", prompt="Write a short fictional riddle."):
        _, token = self.preview(spec, prompt)
        reply = self.command(f"/automate confirm {token}")
        return reply.split()[1].removesuffix(".")


def test_empty_profile_and_explicit_confirmation(service):
    assert service.command("/automation preview") is None
    assert service.command("/automate status") == "No schedules."
    assert service.service.tick() is None
    assert not service.profile.exists()
    reply, token = service.preview(prompt=r"/review C:\example and $() as literal model input")
    assert "Preview only" in reply and "Tools: none" in reply
    assert r"/review C:\example and $()" in reply
    assert service.command("/automate status") == "No schedules."
    assert service.service.tick() is None
    service.service = service.open()
    assert service.command(f"/automate confirm {token}").startswith("Enabled ")
    with pytest.raises(ScheduleError, match="already used"):
        service.command(f"/automate confirm {token}")
    service.clock.advance(minutes=5)
    assert service.open().tick()
    assert service.calls[0].prompt == r"/review C:\example and $() as literal model input"
    assert service.calls[0].tools == ()
    assert service.open().tick() is None
    assert "A scheduled result." in service.command("/automate history")


@pytest.mark.parametrize("spec", ["every 1m", "every 5m --tool shell", "every 5m --tz ../../private",
                                  "every 5m --missed replay", "every 5m --tz UTC --tz UTC",
                                  "once 2030-01-07T09:10+00:60", "once 2030-01-07T09:10"])
def test_invalid_preview_creates_no_profile(service, spec):
    with pytest.raises(ScheduleError):
        service.preview(spec)
    assert not service.profile.exists()


def test_expired_preview_is_never_activated(service):
    _, token = service.preview()
    service.clock.advance(minutes=5)
    with pytest.raises(ScheduleError, match="expired"):
        service.command(f"/automate confirm {token}")
    assert service.service.tick() is None


def test_pause_resume_cancel_drop_backlog(service):
    ident = service.enable()
    assert ": paused" in service.command(f"/automate pause {ident}")
    service.clock.advance(minutes=17)
    assert not service.service.tick()
    assert ": active" in service.command(f"/automate resume {ident}")
    assert "09:20:00" in service.command(f"/automate status {ident}")
    assert not service.service.tick()
    service.clock.advance(minutes=3)
    assert service.service.tick()
    assert ": cancelled" in service.command(f"/automate cancel {ident}")
    service.clock.advance(minutes=10)
    assert not service.service.tick() and len(service.calls) == 1


@pytest.mark.parametrize("offset, policy, called", [(15, "skip", True), (17, "skip", False),
                                                   (17, "latest", True)])
def test_missed_occurrences_coalesce(service, offset, policy, called):
    ident = service.enable(f"every 5m --missed {policy}")
    service.clock.advance(minutes=offset)
    assert bool(service.open().tick()) == called
    assert not service.open().tick()
    assert "missed" in service.command(f"/automate history {ident}")
    assert "09:20:00" in service.command(f"/automate status {ident}")
    if called:
        assert iso(service.calls[0].due) == "2030-01-07T09:15:00+00:00"


@pytest.mark.parametrize("delay, policy, outcome", [(2, "skip", "completed"), (20, "skip", "missed"),
                                                    (20, "latest", "completed"), (70, "latest", "missed")])
def test_one_off_after_restart(service, delay, policy, outcome):
    ident = service.enable(f"once 2030-01-07T09:02Z --missed {policy}")
    service.clock.advance(minutes=delay)
    service.open().tick()
    assert ": finished" in service.command(f"/automate status {ident}")
    assert outcome in service.command(f"/automate history {ident}")
    assert not service.open().tick() and len(service.calls) == (outcome == "completed")


def test_trust_and_config_changes_cannot_silently_resume(service):
    _, token = service.preview()
    service.binding = replace(service.binding, revision="different")
    with pytest.raises(BindingChanged, match="since preview"):
        service.command(f"/automate confirm {token}")
    ident = service.enable()
    service.trusted = False
    service.clock.advance(minutes=5)
    assert not service.service.tick()
    assert ": blocked" in service.command(f"/automate status {ident}")
    service.trusted = True
    with pytest.raises(ScheduleError, match="blocked"):
        service.command(f"/automate resume {ident}")
    service.clock.advance(minutes=10)
    assert not service.service.tick() and not service.calls


def test_competing_host_does_not_dispatch_claimed_run(service):
    ident = service.enable()
    service.clock.advance(minutes=5)
    entered, release = threading.Event(), threading.Event()

    def hold(run):
        service.calls.append(run)
        entered.set()
        assert release.wait(10)
        return "done"

    with ThreadPoolExecutor(max_workers=1) as pool:
        active = pool.submit(service.open(hold).tick)
        try:
            assert entered.wait(10)
            assert "running" in service.command("/automate history")
            assert service.open().tick() is None
            assert ": paused" in service.command(f"/automate pause {ident}")
        finally:
            release.set()
        assert active.result(timeout=10)
    assert len(service.calls) == 1 and "completed" in service.command("/automate history")


def test_crash_after_send_does_not_replay_claim(service):
    def crash(run):
        service.calls.append(run)
        raise SystemExit

    service.enable("once 2030-01-07T09:05Z")
    service.clock.advance(minutes=5)
    with pytest.raises(SystemExit):
        service.open(crash).tick()
    assert service.open().tick() is None
    assert "unknown" in service.command("/automate history")
    assert len(service.calls) == 1


def test_failed_claim_write_prevents_dispatch(service, monkeypatch):
    service.enable()
    service.clock.advance(minutes=5)

    def disk_failed(*args, **kwargs):
        raise OSError("simulated disk failure")

    monkeypatch.setattr(schedules.osutil, "atomic_write_text", disk_failed)
    with pytest.raises(OSError, match="simulated disk"):
        service.service.tick()
    assert not service.calls


def test_invalid_store_is_never_replaced(service):
    service.enable()
    service.service.path.write_text("[invalid json", encoding="utf-8")
    service.clock.advance(minutes=5)
    with pytest.raises(ScheduleError, match="data is invalid"):
        service.service.tick()
    assert service.service.path.read_text(encoding="utf-8") == "[invalid json"
    assert not service.calls


def test_dst_gap_and_fold():
    try:
        zone("America/New_York")
    except ScheduleError:
        pytest.skip("IANA time zone data not installed")
    weekly = rule(["weekly", "sun", "02:30"], "America/New_York")
    daily = rule(["daily", "01:30"], "America/New_York")
    spring = timestamp(datetime.fromisoformat("2030-03-09T12:00:00+00:00"))
    autumn = timestamp(datetime.fromisoformat("2030-11-03T04:00:00+00:00"))
    assert iso(calendar_at(weekly, spring, future=True)) == "2030-03-17T06:30:00+00:00"
    first = calendar_at(daily, autumn, future=True)
    assert iso(first) == "2030-11-03T05:30:00+00:00"
    assert iso(calendar_at(daily, first, future=True)) == "2030-11-04T06:30:00+00:00"
    with pytest.raises(ScheduleError, match="skipped or repeated"):
        rule(["once", "2030-11-03T01:30"], "America/New_York")
    assert iso(rule(["once", "2030-11-03T01:30-05:00"], None)["at"]) == "2030-11-03T06:30:00+00:00"


def test_offset_one_off_works_without_iana_database(service):
    ident = service.enable("once 2030-01-07T15:00 --tz +05:30")
    service.clock.advance(minutes=30)
    assert service.open().tick()
    assert service.calls[0].zone_name == "+05:30"
    assert "completed" in service.command(f"/automate history {ident}")


def run_for(name, tools=()):
    binding = Binding(name, "model-a", "https://model.invalid/v1/fake", "approved")
    return Run("id", Path("unused"), binding, "/command $(literal)", tools, 1894006800, "UTC")


def model_reply(name, tool=None, arguments="{}"):
    if name == providers.RESPONSES:
        item = ({"type": "function_call", "id": "item", "name": tool, "call_id": "call", "arguments": arguments}
                if tool else {"type": "message", "role": "assistant",
                              "content": [{"type": "output_text", "text": "ok"}]})
        return {"status": "completed", "output": [item]}
    if name == providers.CHAT:
        msg = {"tool_calls": [{"type": "function", "id": "call", "function": {"name": tool, "arguments": arguments}}]}
        return {"choices": [{"finish_reason": "tool_calls" if tool else "stop",
                             "message": msg if tool else {"content": "ok"}}]}
    content = {"type": "tool_use", "id": "call", "name": tool, "input": json.loads(arguments)}
    return {"stop_reason": "tool_use" if tool else "end_turn",
            "content": [content if tool else {"type": "text", "text": "ok"}]}


@pytest.mark.parametrize("provider", [providers.RESPONSES, providers.CHAT, providers.ANTHROPIC])
@pytest.mark.parametrize("with_tool", [False, True])
def test_real_dispatch_shapes_with_fake_http(provider, with_tool):
    run = run_for(provider, (schedules.TOOL,) if with_tool else ())
    calls = []

    def post(url, headers, body):
        assert url == run.binding.destination
        assert (headers.get("x-api-key") or headers.get("Authorization", "").removeprefix("Bearer ")) == "fixture-key"
        calls.append(body)
        return model_reply(provider, schedules.TOOL if with_tool and len(calls) == 1 else None)

    model = ModelDispatch(lambda _: Target(run.binding, run.binding.destination, "fixture-key"), post)
    assert model(run) == "ok"
    assert len(calls) == (2 if with_tool else 1)
    first = calls[0]
    assert run.prompt in json.dumps(first) and first["stream"] is False
    assert any(first.get(field) == 1024 for field in ("max_tokens", "max_output_tokens", "max_completion_tokens"))
    assert ("tools" in first) == with_tool
    if with_tool:
        assert "scheduled_utc" in json.dumps(calls[1]) and "tool_choice" in calls[1]


@pytest.mark.parametrize("tools, name, args", [((), "scheduled_time", "{}"), (("scheduled_time",), "shell", "{}"),
                                                (("scheduled_time",), "scheduled_time", '{"path":"x"}')])
def test_dispatch_rejects_tool_escalation(tools, name, args):
    run = run_for(providers.RESPONSES, tools)
    calls = []

    def post(*request):
        calls.append(request)
        return model_reply(providers.RESPONSES, name, args)

    model = ModelDispatch(lambda _: Target(run.binding, run.binding.destination, None), post)
    with pytest.raises(ValueError):
        model(run)
    assert len(calls) == 1


def test_dispatch_revalidates_target_before_followup():
    run = run_for(providers.RESPONSES, ("scheduled_time",))
    current = Target(run.binding, run.binding.destination, None)
    calls = []

    def post(*request):
        nonlocal current
        calls.append(request)
        current = replace(current, binding=replace(run.binding, revision="changed"))
        return model_reply(providers.RESPONSES, "scheduled_time")

    with pytest.raises(BindingChanged):
        ModelDispatch(lambda _: current, post)(run)
    assert len(calls) == 1


def test_profile_resolver_blocks_changes_to_connection_and_credentials(service, monkeypatch):
    cfg = {"provider": providers.CHAT, "model": "example", "api_base": "https://model.invalid/v1", "auth": "api_key",
           "api_key_env": "FIXTURE_SCHEDULE_KEY"}
    monkeypatch.setattr(schedules_model.session, "read_settings", lambda: {"input": "fake"})
    monkeypatch.setattr(schedules_model.session, "project_key", str)
    monkeypatch.setattr(schedules_model.session, "trust", lambda _: True)
    monkeypatch.setattr(schedules_model.session, "new_config", lambda *_, **__: dict(cfg))
    monkeypatch.setenv("FIXTURE_SCHEDULE_KEY", "fixture-key-1")
    real = schedules_model.profile_target(service.cwd.resolve())
    assert real.binding.destination == "https://model.invalid"
    assert real.url == "https://model.invalid/v1/chat/completions"
    assert "fixture-key" not in repr(real)
    monkeypatch.setenv("FIXTURE_SCHEDULE_KEY", "fixture-key-2")
    assert schedules_model.profile_target(service.cwd.resolve()).binding != real.binding
    cfg.update(api_base="https://credentials@model.invalid/v1")
    with pytest.raises(BindingChanged, match="embedded credentials"):
        schedules_model.profile_target(service.cwd.resolve())


def test_config_change_after_durable_claim_blocks_dispatch(service):
    ident = service.enable()
    service.clock.advance(minutes=5)
    old = service.binding
    after = replace(old, revision="changed after claim")
    bindings = iter([old, after])
    service.service.resolve = lambda _: next(bindings)
    assert service.service.tick()
    assert "blocked" in service.command(f"/automate history {ident}")
    assert not service.calls


def test_http_transport_rejects_redirects_and_large_replies(monkeypatch):
    import httpx2 as httpx

    served = []
    replies = iter([
        httpx.Response(307, headers={"Location": "https://other.invalid/v1"}),
        httpx.Response(200, stream=httpx.ByteStream(b" " * 100)),
        httpx.Response(200, stream=httpx.ByteStream(b'{"status":"completed"}')),
    ])

    def fake_request(request):
        served.append((request.method, str(request.url)))
        return next(replies)

    client = httpx.AsyncClient
    transport = httpx.MockTransport(fake_request)
    monkeypatch.setattr(httpx, "AsyncClient", lambda **opts: client(transport=transport, **opts))
    monkeypatch.setattr(schedules_model, "MAX_BYTES", 30)
    url = "https://model.invalid/v1/responses"
    with pytest.raises(httpx.HTTPStatusError):
        asyncio.run(schedules_model._http(url, {}, {}))
    with pytest.raises(ValueError, match="too large"):
        asyncio.run(schedules_model._http(url, {}, {}))
    assert asyncio.run(schedules_model._http(url, {}, {})) == {"status": "completed"}
    assert served == [("POST", url)] * 3


def test_product_factory_refuses_profile_switch(service, monkeypatch):
    def load_target(_):
        pytest.fail("Do not read another profile's configuration")

    monkeypatch.setattr(schedules_model, "profile_target", load_target)
    monkeypatch.setenv("FREEHAND_HOME", str(service.profile))
    installed = schedules_model.for_profile(service.profile)
    assert not installed.tick() and not service.profile.exists()
    monkeypatch.setenv("FREEHAND_HOME", str(service.profile / "other"))
    command = "/automate preview every 5m -- Fixture only"
    with pytest.raises(ScheduleError, match="active session"):
        installed.command(command, service.cwd)
    with pytest.raises(BindingChanged, match="profile changed"):
        installed.command(command, service.cwd, session_id="fixture-session")
    assert not service.profile.exists()



def test_preview_is_bound_to_resolved_project_and_session(service):
    svc = service.service
    other = service.cwd.parent / "other-project"
    other.mkdir()
    preview = svc.command("/automate preview every 5m -- Fixture only", service.cwd, session_id="fixture-session-a")
    token = preview.split("/automate confirm ")[-1].split()[0]
    confirm = f"/automate confirm {token}"
    for cwd, session_id in ((other, "fixture-session-a"), (service.cwd, "fixture-session-b"), (service.cwd, None)):
        with pytest.raises(ScheduleError, match="same session and project folder"):
            svc.command(confirm, cwd, session_id=session_id)
        assert svc.command("/automate status", cwd) == "No schedules."
    alias = other / ".." / service.cwd.name
    assert service.open().command(confirm, alias, session_id="fixture-session-a").startswith("Enabled ")
    state = json.loads(svc.path.read_text(encoding="utf-8"))
    assert not state["previews"] and "session_id" not in next(iter(state["jobs"].values()))


def test_unscoped_legacy_preview_requires_new_confirmation(service):
    _, token = service.preview()
    path = service.service.path
    state = json.loads(path.read_text(encoding="utf-8"))
    del state["previews"][token]["session_id"]
    path.write_text(json.dumps(state), encoding="utf-8")
    with pytest.raises(ScheduleError, match="same session and project folder"):
        service.command(f"/automate confirm {token}")
    assert service.command("/automate status") == "No schedules."


@pytest.mark.parametrize("mode", [None, "auto", "chatgpt", "google"])
def test_implicit_auth_refused_before_credential_lookup(service, monkeypatch, mode):
    providers_session = schedules_model.session
    cfg = {"provider": providers.RESPONSES, "model": "fixture", "auth": mode}
    monkeypatch.setattr(providers_session, "read_settings", lambda: {})
    monkeypatch.setattr(providers_session, "project_key", str)
    monkeypatch.setattr(providers_session, "trust", lambda _: True)
    monkeypatch.setattr(providers_session, "new_config", lambda *_, **__: cfg)
    monkeypatch.setattr(providers, "api_key", lambda _: pytest.fail("May not read an API key in implicit auth"))
    with pytest.raises(BindingChanged, match="explicit auth"):
        schedules_model.profile_target(service.cwd.resolve())


def test_explicit_auth_is_previewed_and_never_falls_back(service, monkeypatch, isolated_home):
    cwd = service.cwd.resolve()
    cfg = {"provider": providers.RESPONSES, "model": "fixture", "api_base": "https://model.invalid/v1",
           "api_key_env": "FIXTURE_SCHEDULE_KEY", "auth": "api_key", "projects": {str(cwd): "trusted"}}
    isolated_home.mkdir(exist_ok=True)
    config = isolated_home / "config.json"
    config.write_text(json.dumps(cfg), encoding="utf-8")
    monkeypatch.setattr(schedules_model.session, "project_key", str)
    lookup = []

    def api_key(name):
        lookup.append(name)
        return "fixture-key" if len(lookup) == 1 else None

    monkeypatch.setattr(providers, "api_key", api_key)
    svc = schedules_model.for_profile(isolated_home)
    command = "/automate preview every 5m -- Fixture only"
    preview = svc.command(command, cwd, session_id="fixture-session")
    assert "Authentication: api_key" in preview and "fixture-key" not in preview
    assert "fixture-key" not in svc.path.read_text(encoding="utf-8")
    token = preview.split("/automate confirm ")[-1].split()[0]
    with pytest.raises(BindingChanged, match="API key is required"):
        svc.command(f"/automate confirm {token}", cwd, session_id="fixture-session")
    cfg["auth"] = "none"
    config.write_text(json.dumps(cfg), encoding="utf-8")
    with pytest.raises(BindingChanged, match="changed since preview"):
        svc.command(f"/automate confirm {token}", cwd, session_id="fixture-session")
    assert "Authentication: none" in svc.command(command, cwd, session_id="fixture-session")
    assert lookup == ["FIXTURE_SCHEDULE_KEY"] * 2


def test_only_effective_account_connection_and_trust_bind_schedule(service, monkeypatch, isolated_home):
    cwd = service.cwd.resolve()
    cfg = {"model": "gw-fixture", "gateway": {"api_base": "https://model.invalid/v1",
           "api_key_env": "FIXTURE_SCHEDULE_KEY", "accounts": {"gw-": "account-a", "other-": "unused-a"}},
           "projects": {str(cwd): "trusted"}}
    isolated_home.mkdir(exist_ok=True)
    path = isolated_home / "config.json"

    def save():
        path.write_text(json.dumps(cfg), encoding="utf-8")

    save()
    monkeypatch.setattr(schedules_model.session, "project_key", str)
    monkeypatch.setenv("FIXTURE_SCHEDULE_KEY", "fixture-key")
    service.service.resolve = lambda path: schedules_model.profile_target(path).binding
    original = service.service.resolve(cwd)
    assert original.model == "gw/fixture@account-a"
    _, token = service.preview()
    cfg["projects"][str(cwd.parent / "unrelated")] = "untrusted"
    cfg["gateway"]["accounts"]["other-"] = "unused-b"
    cfg.update(active_connection="same-route-label", reasoning_effort="low")
    save()
    assert service.service.resolve(cwd) == original
    ident = service.command(f"/automate confirm {token}").split()[1].removesuffix(".")
    service.clock.advance(minutes=5)
    assert service.service.tick() and len(service.calls) == 1
    cfg["gateway"]["accounts"]["gw-"] = "account-b"
    save()
    assert service.service.resolve(cwd) != original
    service.clock.advance(minutes=5)
    assert service.service.tick() is None and len(service.calls) == 1
    assert "blocked" in service.command(f"/automate history {ident}")
    cfg["projects"][str(cwd)] = "untrusted"
    save()
    with pytest.raises(BindingChanged, match="explicit trust"):
        service.service.resolve(cwd)


def test_settings_snapshot_must_stay_coherent_during_resolution(service, monkeypatch):
    profile = schedules_model.session
    snapshots = iter([{"theme": "one"}, {"theme": "two"}])
    monkeypatch.setattr(profile, "read_settings", lambda: next(snapshots))
    monkeypatch.setattr(profile, "project_key", str)
    monkeypatch.setattr(profile, "trust", lambda _: True)
    monkeypatch.setattr(profile, "new_config", lambda *_, **__: {
        "provider": providers.RESPONSES, "model": "fixture", "auth": "none"})
    with pytest.raises(BindingChanged, match="settings changed while resolving"):
        schedules_model.profile_target(service.cwd.resolve())


def test_profile_switch_during_resolution_invalidates_target(service, monkeypatch):
    monkeypatch.setenv("FREEHAND_HOME", str(service.profile))

    def switch(_):
        monkeypatch.setenv("FREEHAND_HOME", str(service.profile / "other"))
        return Target(service.binding, service.binding.destination, None)

    monkeypatch.setattr(schedules_model, "profile_target", switch)
    with pytest.raises(BindingChanged, match="profile changed"):
        schedules_model.for_profile(service.profile).resolve(service.cwd)
    assert not service.profile.exists()


@pytest.mark.parametrize("with_tool", [False, True])
@pytest.mark.parametrize("reason", [None, "", "length", "content_filter"])
def test_chat_requires_successful_finish_reason_before_using_reply_or_tool(with_tool, reason):
    run = run_for(providers.CHAT, (schedules.TOOL,) if with_tool else ())
    payload = model_reply(providers.CHAT, schedules.TOOL if with_tool else None)
    choice = payload["choices"][0]
    if reason is None:
        del choice["finish_reason"]
    else:
        choice["finish_reason"] = reason
    requests = []

    def post(*request):
        requests.append(request)
        return payload

    with pytest.raises(ValueError, match="did not complete"):
        ModelDispatch(lambda _: Target(run.binding, run.binding.destination, None), post)(run)
    assert len(requests) == 1


@pytest.mark.parametrize("encoding, case, error", [
    ("gzip", "valid", None), ("deflate", "valid", None), ("GZip", "valid", None),
    ("gzip", "decoded_limit", "too large"), ("gzip", "encoded_limit", "too large"),
    ("gzip", "truncated", "Incomplete"), ("deflate", "trailing", "Invalid"),
    ("gzip", "corrupt", "Invalid"), ("br", "valid", "Unsupported"), ("gzip, gzip", "valid", "Unsupported"),
])
def test_http_transport_bounds_and_validates_compression(monkeypatch, encoding, case, error):
    import gzip
    import zlib

    import httpx2 as httpx

    class Chunks(httpx.AsyncByteStream):
        async def __aiter__(self):
            # Exercise the header, payload and checksum across separate transport reads.
            for i in range(0, len(payload), 3):
                yield payload[i:i + 3]

    content = b'{"status":"completed"}'
    plain = content + b" " * 2048 if case == "decoded_limit" else content
    payload = (zlib.compress if encoding == "deflate" else gzip.compress)(plain)
    if case == "truncated":
        payload = payload[:-1]
    elif case == "trailing":
        payload += b"junk"
    elif case == "corrupt":
        payload = payload[:-1] + bytes([payload[-1] ^ 1])
    limit = max(len(payload), len(plain)) if case == "valid" else 256
    if case == "encoded_limit":
        limit = len(payload) - 1
    monkeypatch.setattr(schedules_model, "MAX_BYTES", limit)
    transport = httpx.MockTransport(lambda _: httpx.Response(
        200, headers={"Content-Encoding": encoding}, stream=Chunks()))
    client = httpx.AsyncClient
    monkeypatch.setattr(httpx, "AsyncClient", lambda **opts: client(transport=transport, **opts))
    call = schedules_model._http("https://model.invalid/v1/responses", {"Accept-Encoding": "identity"}, {})
    if error:
        with pytest.raises(ValueError, match=error):
            asyncio.run(call)
    else:
        assert asyncio.run(call) == {"status": "completed"}
