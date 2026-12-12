"""Synthetic OAuth issuer, resource, and actual loopback callback. No external I/O."""
from __future__ import annotations

import base64
import hashlib
import io
import json
import os
import secrets
import ssl
import subprocess
import sys
import time
import urllib.parse
import urllib.request
import urllib.response
from concurrent.futures import ThreadPoolExecutor
from email.message import Message
from pathlib import Path
from threading import Event

import pytest

from freehand import mcp, mcp_oauth, mcp_oauth_store

RESOURCE = "https://mcp.example.test/mcp"
ISSUER = "https://id.example.test/tenant"
METADATA = "https://id.example.test/.well-known/oauth-authorization-server/tenant"
AUTHORIZE = "https://id.example.test/authorize"
TOKEN = "https://id.example.test/token"
REGISTER = "https://id.example.test/register"
PRM = "https://mcp.example.test/metadata"
SPEC = {"url": RESOURCE, "oauth": {"issuer": ISSUER}}
NAME = "sample"


def _reply(req, status, payload=None, headers=None):
    meta = Message()
    meta["Content-Type"] = "application/json"
    for k, v in (headers or {}).items():
        meta[k] = v
    response = urllib.response.addinfourl(io.BytesIO(json.dumps(payload).encode()), meta, req.full_url, status)
    response.msg = "Mocked response"
    return response


class Issuer:
    def __init__(self):
        self.access, self.refresh, self.code = (secrets.token_urlsafe(32) for _ in range(3))
        self.requests = []
        self.forms = []
        self.reg = None
        self.prm_url = PRM
        self.protected = {"resource": RESOURCE, "authorization_servers": [ISSUER]}
        self.metadata = {"issuer": ISSUER, "authorization_endpoint": AUTHORIZE, "token_endpoint": TOKEN,
                         "registration_endpoint": REGISTER, "code_challenge_methods_supported": ["S256"],
                         "authorization_response_iss_parameter_supported": True}
        self.token_redirect = None
        self.resource_redirect = None
        self.reject_grant = False
        self.rejected = set()
        self.http_methods = []
        self.resource_headers = []

    def handle(self, req):
        url = req.full_url
        self.requests.append(url)
        if url == RESOURCE and not req.get_header("Authorization"):
            return _reply(req, 401, headers={"WWW-Authenticate": f'Bearer resource_metadata="{self.prm_url}", '
                                                              'scope="read tools"'})
        if url == PRM:
            return _reply(req, 200, self.protected)
        if url == METADATA:
            return _reply(req, 200, self.metadata)
        if url == REGISTER:
            self.reg = json.loads(req.data)
            return _reply(req, 201, {"client_id": "example-client", "token_endpoint_auth_method": "none"})
        if url == TOKEN:
            form = dict(urllib.parse.parse_qsl(req.data.decode("ascii")))
            self.forms.append(form)
            if self.token_redirect:
                return _reply(req, 307, headers={"Location": self.token_redirect})
            if self.reject_grant:
                return _reply(req, 400, {"error": "invalid_grant", "error_description": self.refresh})
            if form["grant_type"] == "refresh_token":
                assert form["refresh_token"] == self.refresh
                self.access, self.refresh = secrets.token_urlsafe(32), secrets.token_urlsafe(32)
            else:
                assert form["code"] == self.code
            return _reply(req, 200, {"access_token": self.access, "refresh_token": self.refresh,
                                     "token_type": "Bearer", "expires_in": 3600})
        if url == RESOURCE:
            self.http_methods.append(json.loads(req.data)["method"])
            token = req.get_header("Authorization")
            self.resource_headers.append(dict(req.header_items()))
            if self.resource_redirect:
                return _reply(req, 302, headers={"Location": self.resource_redirect})
            if token in self.rejected:
                return _reply(req, 401, {"reflected": token})
            assert token == "Bearer " + self.access
            request = json.loads(req.data)
            return _reply(req, 200, {"jsonrpc": "2.0", "id": request.get("id"), "result": {"tools": []}})
        raise AssertionError("An unapproved destination was contacted")


@pytest.fixture
def issuer(monkeypatch, tmp_path):
    monkeypatch.setattr(mcp_oauth.auth, "home", lambda: tmp_path)
    # Simulate the platform encryption boundary; don't touch the actual Windows user's credential keys.
    if os.name == "nt":
        monkeypatch.setattr(mcp_oauth_store, "_dpapi", lambda data, protect: bytes(b ^ 255 for b in data))
    backend = Issuer()
    monkeypatch.setattr(mcp_oauth, "_tls_context", lambda: ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT))
    monkeypatch.setattr(urllib.request.HTTPSHandler, "https_open", lambda self, req: backend.handle(req))
    return backend


def _status():
    return mcp.oauth_action(NAME, SPEC, "status")


def _begin():
    url = mcp.oauth_action(NAME, SPEC, "start")["authorization_url"]
    parts = urllib.parse.urlsplit(url)
    assert urllib.parse.urlunsplit(parts._replace(query="")) == AUTHORIZE
    return dict(urllib.parse.parse_qsl(parts.query))


def _callback(query, issuer, *, code=None, **override):
    args = {"state": query["state"], "iss": ISSUER, "code": code or issuer.code, **override}
    url = query["redirect_uri"] + "?" + urllib.parse.urlencode(args)
    request = mcp_oauth.opener()
    try:
        with request.open(url, timeout=2) as reply:
            assert reply.headers["Cache-Control"] == "no-store"
            return reply.status
    except urllib.error.HTTPError as error:
        with error:
            return error.code


def _settle():
    until = time.monotonic() + 6
    while time.monotonic() < until:
        result = _status()
        if result["state"] != "pending":
            return result
        time.sleep(0.02)
    pytest.fail("Timed out waiting for the synthetic loopback callback")


def _login(issuer):
    query = _begin()
    assert _callback(query, issuer) == 200
    assert _settle() == {"state": "signed_in"}
    return query


def test_explicit_signin_pkce_loopback_and_http(issuer, tmp_path, capsys):
    with pytest.raises(mcp.McpError, match="Sign in"):
        mcp.Http(SPEC, name=NAME).send({"method": "initialize"})
    assert issuer.requests == []
    query = _begin()
    assert _status() == {"state": "pending"}
    assert query["resource"] == RESOURCE and query["scope"] == "read tools"
    assert query["code_challenge_method"] == "S256"
    assert urllib.parse.urlsplit(query["redirect_uri"]).hostname == "127.0.0.1"
    assert issuer.reg == {"client_name": "Freehand", "redirect_uris": [query["redirect_uri"]],
                          "grant_types": ["authorization_code", "refresh_token"], "response_types": ["code"],
                          "token_endpoint_auth_method": "none"}
    assert _callback(query, issuer, state=secrets.token_urlsafe(20)) == 400
    assert _callback(query, issuer, iss="https://wrong.example.test") == 400
    assert issuer.forms == []
    assert _callback(query, issuer) == 200
    assert _settle() == {"state": "signed_in"}
    form, = issuer.forms
    assert form["grant_type"] == "authorization_code" and form["resource"] == RESOURCE
    expected = base64.urlsafe_b64encode(hashlib.sha256(form["code_verifier"].encode()).digest()).decode().rstrip("=")
    assert query["code_challenge"] == expected
    assert query["redirect_uri"] == form["redirect_uri"]
    with mcp.Client(NAME, SPEC) as client:
        assert client.tools() == []
    credential, = (tmp_path / "mcp-oauth").glob("*.bin")
    if os.name == "nt":
        assert issuer.access.encode() not in credential.read_bytes()
    else:
        assert credential.stat().st_mode & 0o077 == 0
    assert mcp.oauth_action(NAME, SPEC, "sign-out") == {"state": "sign_in_required"}
    assert not credential.exists()
    assert _status() == {"state": "sign_in_required"}
    assert capsys.readouterr() == ("", "")


def test_unauthorized_refreshes_once_and_meta_errors_are_private(issuer):
    _login(issuer)
    issuer.rejected.add("Bearer " + issuer.access)
    transport = mcp.Http(SPEC, name=NAME)
    transport.send({"method": "initialize", "id": 1})
    assert issuer.http_methods == ["initialize", "initialize"]
    assert len(issuer.forms) == 2
    assert issuer.forms[-1]["grant_type"] == "refresh_token"
    assert issuer.forms[-1]["resource"] == RESOURCE
    issuer.rejected.add("Bearer " + issuer.access)
    with pytest.raises(mcp.McpError, match="Retry the operation"):
        transport.send({"method": "tools/call", "id": 2})
    assert issuer.http_methods.count("tools/call") == 1
    issuer.rejected.add("Bearer " + issuer.access)
    issuer.reject_grant = True
    with pytest.raises(mcp.McpError, match="Sign in") as error:
        transport.send({"method": "tools/list", "id": 3})
    assert issuer.refresh not in str(error.value)
    assert _status() == {"state": "sign_in_required"}


def test_expiration_and_two_consumers_refresh_rotation_once(issuer):
    _login(issuer)
    cfg = mcp_oauth.config(SPEC)
    store = cfg.store(NAME)
    with store.locked(create=True):
        store.write({**store.read(), "expires_at": time.time() - 1})
    with ThreadPoolExecutor(max_workers=2) as executor:
        tokens = list(executor.map(lambda _: mcp_oauth.access(NAME, cfg)[0], range(2)))
    assert all(token == issuer.access for token in tokens)
    assert [form["grant_type"] for form in issuer.forms] == ["authorization_code", "refresh_token"]


@pytest.mark.parametrize("fault,match", [
    ("prm-origin", "different host"), ("issuer-consent", "explicitly"), ("resource", "resource URL"),
    ("endpoint", "different host"), ("pkce", "S256"), ("issuer-id", "trusted issuer URL"),
])
def test_discovery_rejects_untrusted_metadata(issuer, fault, match):
    spec = SPEC
    if fault == "prm-origin":
        issuer.prm_url = "https://other.example.test/metadata"
    elif fault == "issuer-consent":
        spec = {"url": RESOURCE, "oauth": True}
    elif fault == "resource":
        issuer.protected["resource"] += "/different"
    elif fault == "endpoint":
        issuer.metadata["token_endpoint"] = "https://other.example.test/token"
    elif fault == "pkce":
        issuer.metadata["code_challenge_methods_supported"] = ["plain"]
    else:
        issuer.metadata["issuer"] += "/different"
    with pytest.raises(mcp.McpError, match=match):
        mcp.oauth_action(NAME, spec, "start")
    assert set(issuer.requests) <= {RESOURCE, PRM, METADATA}


def test_token_and_resource_redirects_never_forward_credentials(issuer):
    issuer.token_redirect = "https://other.example.test/token"
    assert _callback(_begin(), issuer) == 200
    assert _settle() == {"state": "error", "error": "The MCP OAuth endpoint returned HTTP 307."}
    assert issuer.token_redirect not in issuer.requests
    issuer.token_redirect = None
    _login(issuer)
    issuer.resource_redirect = "https://other.example.test/mcp"
    with pytest.raises(mcp.McpError, match="HTTP 302"):
        mcp.Http(SPEC, name=NAME).send({"method": "initialize"})
    assert issuer.resource_redirect not in issuer.requests


def test_signout_cancels_pending_callback(issuer):
    query = _begin()
    mcp.oauth_action(NAME, SPEC, "sign-out")
    try:
        assert _callback(query, issuer) == 404
    except (OSError, urllib.error.URLError):
        pass
    assert _status() == {"state": "sign_in_required"}
    assert issuer.forms == []


def _sign_out_elsewhere(tmp_path):
    script = """
import json
import sys
from pathlib import Path
sys.path.insert(0, sys.argv[1])
from freehand import mcp_oauth
mcp_oauth.auth.home = lambda: Path(sys.argv[2])
cfg = mcp_oauth.config(json.loads(sys.argv[4]))
assert mcp_oauth.sign_out(sys.argv[3], cfg) == {"state": "sign_in_required"}
"""
    result = subprocess.run(
        [sys.executable, "-B", "-c", script, str(Path(mcp_oauth.__file__).resolve().parents[1]),
         str(tmp_path), NAME, json.dumps(SPEC)],
        cwd=tmp_path, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0), capture_output=True, timeout=10,
    )
    assert result.returncode == 0, result.stderr.decode(errors="replace")


def _watch_callback(monkeypatch):
    finished = Event()
    complete = mcp_oauth._complete

    def watch(*args):
        try:
            complete(*args)
        finally:
            finished.set()

    monkeypatch.setattr(mcp_oauth, "_complete", watch)
    return finished


def _hold_reply(issuer, monkeypatch, grant):
    arrived, release = Event(), Event()
    handle = issuer.handle

    def hold(req):
        response = handle(req)
        if req.full_url == TOKEN and issuer.forms[-1]["grant_type"] == grant and not arrived.is_set():
            arrived.set()
            assert release.wait(25), "The synthetic token response was not released"
        return response

    monkeypatch.setattr(issuer, "handle", hold)
    return arrived, release


def test_other_process_signout_rejects_an_old_callback_before_exchange(issuer, monkeypatch, tmp_path):
    finished = _watch_callback(monkeypatch)
    query = _begin()
    _sign_out_elsewhere(tmp_path)
    _callback(query, issuer)
    assert finished.wait(5)
    assert issuer.forms == []
    assert not list((tmp_path / "mcp-oauth").glob("*.bin"))
    assert _status() == {"state": "sign_in_required"}
    _login(issuer)


def test_other_process_signout_discards_callback_token_reply(issuer, monkeypatch, tmp_path):
    finished = _watch_callback(monkeypatch)
    arrived, release = _hold_reply(issuer, monkeypatch, "authorization_code")
    query = _begin()
    try:
        assert _callback(query, issuer) == 200
        assert arrived.wait(5)
        _sign_out_elsewhere(tmp_path)
    finally:
        release.set()
        assert finished.wait(5)
    assert not list((tmp_path / "mcp-oauth").glob("*.bin"))
    assert _status() == {"state": "sign_in_required"}
    _login(issuer)


@pytest.mark.parametrize("invalid_grant", [False, True])
def test_other_process_signout_discards_refresh_without_touching_new_login(
    issuer, monkeypatch, tmp_path, invalid_grant,
):
    _login(issuer)
    cfg = mcp_oauth.config(SPEC)
    rejected, old_login = mcp_oauth.access(NAME, cfg)
    issuer.reject_grant = invalid_grant
    arrived, release = _hold_reply(issuer, monkeypatch, "refresh_token")
    with ThreadPoolExecutor(max_workers=1) as executor:
        future = executor.submit(mcp_oauth.access, NAME, cfg, rejected, old_login)
        try:
            assert arrived.wait(5)
            _sign_out_elsewhere(tmp_path)
            assert _status() == {"state": "sign_in_required"}
            assert not list((tmp_path / "mcp-oauth").glob("*.bin"))
            issuer.reject_grant = False
            issuer.access, issuer.refresh = secrets.token_urlsafe(32), secrets.token_urlsafe(32)
            _login(issuer)
            new_token, new_login = mcp_oauth.access(NAME, cfg)
            assert new_login != old_login
        finally:
            release.set()
        with pytest.raises(mcp_oauth.OAuthError, match="Sign in"):
            future.result(timeout=5)
    assert mcp_oauth.access(NAME, cfg) == (new_token, new_login)


def test_interrupted_credential_unlink_cannot_make_old_record_usable(issuer, monkeypatch):
    _login(issuer)
    cfg = mcp_oauth.config(SPEC)
    store = cfg.store(NAME)

    def fail_unlink(self):
        raise PermissionError

    with monkeypatch.context() as patch:
        patch.setattr(mcp_oauth_store.TokenStore, "delete", fail_unlink)
        with pytest.raises(mcp_oauth.OAuthError, match="could not be accessed"):
            mcp_oauth.sign_out(NAME, cfg)
    assert store.path.exists()
    assert _status() == {"state": "sign_in_required"}
    with pytest.raises(mcp_oauth.OAuthError, match="Sign in"):
        mcp_oauth.access(NAME, cfg)
    assert mcp_oauth.sign_out(NAME, cfg) == {"state": "sign_in_required"}
    assert not store.path.exists()


@pytest.mark.parametrize("extra", [
    {"url": "http://mcp.example.test/mcp"}, {"url": "https://mcp.example.test/mcp?key=example"},
    {"headers": {"aUtHoRiZaTiOn": "example header"}}, {"headers": {"Host": "another.example.test"}},
    {"command": "stdio"}, {"headers": "not an object"}, {"oauth": {"client_secret": "unsupported"}},
])
def test_invalid_oauth_config_rejected_before_network(issuer, extra):
    with pytest.raises(mcp.McpError):
        mcp.oauth_action(NAME, {**SPEC, **extra}, "start")
    assert issuer.requests == []


def test_existing_static_http_does_not_use_oauth_opener(monkeypatch):
    monkeypatch.setenv("TEST_MCP_STATIC_HEADER", secrets.token_urlsafe(16))

    def fake_open(req, timeout):
        assert req.get_header("Authorization", "").startswith("Bearer ")
        assert "$" not in req.get_header("Authorization", "")
        return _reply(req, 200, {"jsonrpc": "2.0", "id": 1, "result": {}})

    monkeypatch.setattr(urllib.request, "urlopen", fake_open)
    spec = {"url": "http://legacy.example.test/mcp", "headers": {"Authorization": "Bearer ${TEST_MCP_STATIC_HEADER}"}}
    assert mcp.oauth_action(NAME, spec, "status") == {"state": "disabled"}
    transport = mcp.Http(spec)
    transport.send({"method": "tools/list", "id": 1})
    assert transport.receive(1)["result"] == {}
