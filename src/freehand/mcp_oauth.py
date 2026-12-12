"""Explicit native-app OAuth for configured Streamable HTTP MCP resources."""
from __future__ import annotations

import base64
import hashlib
import hmac
import http.client
import http.server
import json
import math
import re
import secrets
import socket
import socketserver
import ssl
import threading
import time
import urllib.error
import urllib.parse as urlparse
import urllib.request
from dataclasses import dataclass, field
from functools import lru_cache
from typing import Any

from freehand import __version__
from freehand.mcp_oauth_store import OAuthError, TokenStore
from freehand.runtime import auth

_SIGN_IN = "Sign in to this MCP server in Settings."
_CALLBACK = "/oauth/callback"
_BROWSER_TIMEOUT = 300
_NET_TIMEOUT = 8
_LIMIT = 131072
_BEARER = re.compile(r"[A-Za-z0-9._~+/=-]{1,16384}\Z")
_SCOPE = re.compile(r"[\x21\x23-\x5b\x5d-\x7e]{1,200}\Z")


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


@lru_cache(maxsize=1)
def _tls_context():
    context = ssl.create_default_context()
    context.set_alpn_protocols(["http/1.1"])
    return context


def opener():
    https = urllib.request.HTTPSHandler(context=_tls_context())
    return urllib.request.build_opener(urllib.request.ProxyHandler({}), _NoRedirect(), https)


def _url(value: Any) -> urlparse.SplitResult:
    if (not isinstance(value, str) or len(value) > 2048 or not value.isascii()
            or any(ord(c) <= 32 or ord(c) == 127 or c in "\\#?" for c in value)):
        raise OAuthError("MCP OAuth requires HTTPS URLs without queries, fragments or credentials.")
    try:
        parts = urlparse.urlsplit(value)
        if (parts.scheme == "https" and parts.hostname and parts.username is None and parts.port != 0
                and re.fullmatch(r"[A-Za-z0-9.\-]+|[0-9A-Fa-f:.]+", parts.hostname)):
            return parts
    except ValueError:
        pass
    raise OAuthError("MCP OAuth requires HTTPS URLs without queries, fragments or credentials.")


def _origin(value: str) -> tuple[str, int]:
    parts = _url(value)
    return parts.hostname, parts.port or 443


def _pinned(value: Any, reference: str) -> str:
    if _origin(value) != _origin(reference):
        raise OAuthError("MCP OAuth metadata pointed to a different host or port.")
    return value


@dataclass(frozen=True)
class Config:
    resource: str
    issuer: str | None
    client_id: str | None
    scopes: tuple[str, ...]

    def store(self, name: str) -> TokenStore:
        key = hashlib.sha256(json.dumps([name, self.resource, self.issuer, self.client_id, self.scopes])
                             .encode("utf-8")).hexdigest()
        return TokenStore(auth.home(), key)


def config(spec: dict[str, Any]) -> Config | None:
    raw = spec.get("oauth")
    if raw is None or raw is False:
        return None
    if raw is True:
        raw = {}
    if not isinstance(raw, dict) or raw.keys() - {"issuer", "client_id", "scopes"}:
        raise OAuthError("MCP OAuth accepts true or an object with issuer, client_id and scopes.")
    resource = spec.get("url")
    _url(resource)
    headers = spec.get("headers")
    if headers is not None and not isinstance(headers, dict):
        raise OAuthError("MCP OAuth headers must be an object.")
    if spec.get("command") or any(str(k).lower() in {"authorization", "proxy-authorization", "host", "cookie"}
                                  for k in (headers or {})):
        raise OAuthError("MCP OAuth cannot be combined with a command or static credentials.")
    issuer, client_id, scopes = raw.get("issuer"), raw.get("client_id"), raw.get("scopes", [])
    if issuer is not None:
        _url(issuer)
    if client_id is not None and not _public_id(client_id):
        raise OAuthError("MCP OAuth requires a valid public client ID.")
    if not isinstance(scopes, list) or len(scopes) > 32 or not all(
            isinstance(s, str) and _SCOPE.fullmatch(s) for s in scopes):
        raise OAuthError("MCP OAuth scopes must be a list of scope names.")
    return Config(resource, issuer, client_id, tuple(dict.fromkeys(scopes)))


def _public_id(value: Any) -> bool:
    return isinstance(value, str) and re.fullmatch(r"[\x21-\x7e]{1,2048}", value) is not None


class _RemoteError(OAuthError):
    def __init__(self, status: int, invalid_grant: bool = False):
        super().__init__(f"The MCP OAuth endpoint returned HTTP {status}.")
        self.status, self.invalid_grant = status, invalid_grant


def _json(data: bytes) -> dict:
    try:
        if len(data) > _LIMIT:
            raise ValueError
        obj = json.loads(data)
        if isinstance(obj, dict):
            return obj
    except (ValueError, RecursionError):
        pass
    raise OAuthError("The MCP OAuth endpoint returned invalid JSON.")


def _fetch(url: str, *, form: dict | None = None, registration: dict | None = None) -> dict:
    _url(url)
    headers = {"Accept": "application/json"}
    data = None
    if form is not None:
        data = urlparse.urlencode(form).encode("ascii")
        headers["Content-Type"] = "application/x-www-form-urlencoded"
    elif registration is not None:
        data = json.dumps(registration).encode("utf-8")
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers)
    try:
        with opener().open(req, timeout=_NET_TIMEOUT) as resp:
            return _json(resp.read(_LIMIT + 1))
    except urllib.error.HTTPError as exc:
        with exc:
            invalid_grant = False
            if form is not None and exc.code == 400:
                try:
                    invalid_grant = _json(exc.read(_LIMIT + 1)).get("error") == "invalid_grant"
                except (OAuthError, OSError, http.client.HTTPException):
                    pass
        raise _RemoteError(exc.code, invalid_grant) from None
    except (OSError, http.client.HTTPException, ValueError):
        raise OAuthError("The MCP OAuth endpoint could not be reached.") from None


def _challenge(resource: str, protocol: str) -> dict[str, str]:
    message = {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {
        "protocolVersion": protocol, "capabilities": {}, "clientInfo": {"name": "Freehand", "version": __version__}}}
    headers = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream"}
    req = urllib.request.Request(resource, data=json.dumps(message).encode("utf-8"), headers=headers)
    try:
        with opener().open(req, timeout=_NET_TIMEOUT):
            return {}
    except urllib.error.HTTPError as exc:
        with exc:
            if exc.code in (401, 403):
                for header in exc.headers.get_all("WWW-Authenticate", []):
                    chunks = iter(urllib.request.parse_http_list(header))
                    for part in chunks:
                        if part.lower().startswith("bearer "):
                            params = [part[7:]]
                            for item in chunks:
                                if not re.match(r"^[\w-]+\s*=", item):
                                    break
                                params.append(item)
                            try:
                                return {key.lower(): value for key, value in
                                        urllib.request.parse_keqv_list(params).items()}
                            except ValueError:
                                return {}
            if exc.code in (400, 401, 403, 404, 405):
                return {}
        raise _RemoteError(exc.code) from None
    except (OSError, http.client.HTTPException, ValueError):
        raise OAuthError("The MCP server could not be reached for OAuth discovery.") from None


def _first_metadata(urls: list[str]) -> dict:
    for url in dict.fromkeys(urls):
        try:
            return _fetch(url)
        except _RemoteError as exc:
            if exc.status not in (404, 405):
                raise
    raise OAuthError("The MCP server or issuer did not publish OAuth metadata.")


def _supported(metadata: dict, field: str, value: str) -> bool:
    offered = metadata.get(field)
    return isinstance(offered, list) and value in offered


def _discover(cfg: Config, protocol: str) -> tuple[dict, str, tuple[str, ...]]:
    challenge = _challenge(cfg.resource, protocol)
    resource = _url(cfg.resource)
    base = f"https://{resource.netloc}"
    path = resource.path if resource.path != "/" else ""
    if "resource_metadata" in challenge:
        urls = [_pinned(challenge["resource_metadata"], cfg.resource)]
    else:
        prm = base + "/.well-known/oauth-protected-resource"
        urls = [prm + path, prm]
    protected = _first_metadata(urls)
    if protected.get("resource") != cfg.resource:
        raise OAuthError("OAuth metadata does not match the configured MCP resource URL.")
    issuers = protected.get("authorization_servers")
    if not isinstance(issuers, list) or not issuers or not all(isinstance(x, str) for x in issuers):
        raise OAuthError("The MCP resource did not identify its OAuth issuer.")
    if cfg.issuer is not None:
        issuer = cfg.issuer
        if issuer not in issuers:
            raise OAuthError("The configured OAuth issuer is not listed by the MCP resource.")
    elif len(issuers) == 1 and _origin(issuers[0]) == _origin(cfg.resource):
        issuer = issuers[0]
    else:
        raise OAuthError("Set the MCP OAuth issuer explicitly to trust an external or ambiguous issuer.")
    parts = _url(issuer)
    base, path = f"https://{parts.netloc}", parts.path.rstrip("/")
    metadata = _first_metadata([base + "/.well-known/oauth-authorization-server" + path,
                                base + "/.well-known/openid-configuration" + path,
                                base + path + "/.well-known/openid-configuration"])
    if metadata.get("issuer") != issuer:
        raise OAuthError("OAuth metadata does not match the trusted issuer URL.")
    if not _supported(metadata, "code_challenge_methods_supported", "S256"):
        raise OAuthError("The MCP OAuth issuer must advertise PKCE with S256.")
    methods = metadata.get("token_endpoint_auth_methods_supported")
    if methods is not None and not _supported(metadata, "token_endpoint_auth_methods_supported", "none"):
        raise OAuthError("The MCP OAuth issuer must accept public clients without a client secret.")
    _pinned(metadata.get("authorization_endpoint"), issuer)
    _pinned(metadata.get("token_endpoint"), issuer)
    requested = challenge.get("scope", "").split()
    if len(requested) > 32 or not all(_SCOPE.fullmatch(s) for s in requested):
        raise OAuthError("The MCP server requested invalid OAuth scopes.")
    return metadata, issuer, cfg.scopes or tuple(dict.fromkeys(requested))


def _tokens(payload: dict, old: dict | None = None) -> dict:
    token = payload.get("access_token")
    if (not isinstance(token, str) or not _BEARER.fullmatch(token)
            or str(payload.get("token_type", "")).lower() != "bearer"):
        raise OAuthError("The OAuth issuer did not return a valid bearer token.")
    refresh = payload.get("refresh_token", (old or {}).get("refresh_token"))
    if refresh is not None and (not isinstance(refresh, str) or not _public_token(refresh)):
        raise OAuthError("The OAuth issuer returned an invalid refresh token.")
    lifetime = payload.get("expires_in")
    if lifetime is not None:
        if isinstance(lifetime, str) and len(lifetime) <= 10 and re.fullmatch(r"[0-9]+", lifetime):
            lifetime = int(lifetime)
        if type(lifetime) not in (float, int) or not 0 < lifetime <= 315360000:
            raise OAuthError("The OAuth issuer returned an invalid token expiration.")
    return {"access_token": token, "refresh_token": refresh,
            "expires_at": time.time() + lifetime if lifetime is not None else None}


def _public_token(value: str) -> bool:
    return re.fullmatch(r"[\x21-\x7e]{1,16384}", value) is not None


def _saved(store: TokenStore, cfg: Config) -> dict | None:
    record = store.read()
    if record is None:
        return None
    try:
        if (not _public_id(record.get("client_id")) or not _public_id(record.get("login"))
                or not _BEARER.fullmatch(record["access_token"])):
            raise ValueError
        expiry = record["expires_at"]
        if expiry is not None and (type(expiry) not in (int, float) or not math.isfinite(expiry)):
            raise ValueError
        refresh = record.get("refresh_token")
        if refresh is not None and not _public_token(refresh):
            raise ValueError
        issuer = record["issuer"]
        if cfg.issuer is None:
            _pinned(issuer, cfg.resource)
        elif cfg.issuer != issuer:
            raise ValueError
        _pinned(record["token_endpoint"], issuer)
        if cfg.client_id is not None and record["client_id"] != cfg.client_id:
            raise ValueError
    except (KeyError, TypeError, ValueError, OverflowError):
        raise OAuthError("The stored MCP OAuth credentials are invalid. Sign out and sign in again.") from None
    return record


def _credentials(store: TokenStore, cfg: Config, login: str | None) -> dict:
    record = _saved(store, cfg)
    if not record:
        raise OAuthError(_SIGN_IN)
    if login is not None and record["login"] != login:
        raise OAuthError("MCP OAuth sign-in changed. Retry this MCP operation in a new session.")
    return record


def access(name: str, cfg: Config, rejected: str | None = None, login: str | None = None) -> tuple[str, str]:
    store = cfg.store(name)
    if not store.exists():
        raise OAuthError(_SIGN_IN)
    with store.locked():
        record = _credentials(store, cfg, login)
        if _fresh(record) and record["access_token"] != rejected:
            return record["access_token"], record["login"]
        generation, login = record.get("generation"), record["login"]

    # Serialize token rotation without holding the credential lock during network I/O.
    with store.locked(refresh=True):
        with store.locked():
            store.require_generation(generation)
            record = _credentials(store, cfg, login)
            if _fresh(record) and record["access_token"] != rejected:
                return record["access_token"], login
            if not record.get("refresh_token"):
                store.delete()
                raise OAuthError(_SIGN_IN)
        try:
            updated = _fetch(record["token_endpoint"], form={"grant_type": "refresh_token",
                             "refresh_token": record["refresh_token"], "client_id": record["client_id"],
                             "resource": cfg.resource})
        except _RemoteError as exc:
            if not exc.invalid_grant:
                raise
            updated = None
        with store.locked():
            store.require_generation(generation)
            _credentials(store, cfg, login)
            if updated is None:
                store.delete()
                raise OAuthError(_SIGN_IN)
            record.update(_tokens(updated, record))
            store.write(record)
            return record["access_token"], login


def _fresh(record: dict) -> bool:
    expiry = record["expires_at"]
    return expiry is None or expiry > time.time() + (10 if record.get("refresh_token") else 0)



@dataclass
class _Attempt:
    generation: str | None
    expires: float = 0
    state: str = field(default_factory=lambda: secrets.token_urlsafe(32), repr=False)
    response: tuple[str | None, str | None] | None = field(default=None, repr=False)
    stop: threading.Event = field(default_factory=threading.Event, repr=False)
    done: bool = False
    error: str | None = None


class _Loopback(http.server.HTTPServer):
    allow_reuse_address = False
    timeout = 0.5

    def __init__(self, attempt: _Attempt, issuer: str, require_issuer: bool):
        self.attempt, self.issuer, self.require_issuer = attempt, issuer, require_issuer
        super().__init__(("127.0.0.1", 0), _Callback)

    def server_bind(self):
        if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        socketserver.TCPServer.server_bind(self)
        self.server_name, self.server_port = self.server_address

    def get_request(self):
        sock, address = super().get_request()
        sock.settimeout(2)
        return sock, address

    def handle_error(self, request, client_address):
        pass


class _Callback(http.server.BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def _reply(self, status: int, message: str):
        body = ("<!doctype html><meta charset='utf-8'><title>Freehand MCP OAuth</title><p>"
                + message + "</p>").encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Security-Policy", "default-src 'none'; frame-ancestors 'none'")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        server = self.server
        attempt = server.attempt
        expected = f"127.0.0.1:{server.server_port}"
        path, _, query = self.path.partition("?")
        if (self.headers.get_all("Host") != [expected] or path != _CALLBACK or len(query) > 32768
                or attempt.stop.is_set() or time.monotonic() >= attempt.expires):
            self._reply(404, "No active sign-in matches this request.")
            return
        try:
            pairs = urlparse.parse_qsl(query, keep_blank_values=True, max_num_fields=20)
            params = dict(pairs)
            valid = (len(params) == len(pairs) and
                     hmac.compare_digest(params.get("state", "").encode(), attempt.state.encode()))
        except ValueError:
            valid = False
        if not valid or (("iss" in params or server.require_issuer) and params.get("iss") != server.issuer):
            self._reply(400, "The sign-in response did not match this request.")
            return
        code, denied = params.get("code"), params.get("error")
        if denied and code is None:
            attempt.response = None, "The MCP OAuth issuer declined or cancelled sign-in."
        elif code and _public_token(code) and denied is None:
            attempt.response = code, None
        else:
            self._reply(400, "The sign-in response was incomplete.")
            return
        self._reply(200, "Response received. Return to Freehand to finish checking sign-in.")


_guard = threading.Lock()
_attempts: dict[str, _Attempt] = {}


def _current_attempt(store: TokenStore) -> _Attempt | None:
    # Both locks are held by the caller so a stale local attempt cannot shadow the shared state.
    key = str(store.path)
    attempt = _attempts.get(key)
    if attempt is not None and attempt.generation != store.generation():
        attempt.stop.set()
        del _attempts[key]
        return None
    return attempt


def _complete(attempt: _Attempt, server: _Loopback, store: TokenStore, cfg: Config, issuer: str,
              endpoint: str, client_id: str, redirect: str, verifier: str) -> None:
    error = None
    try:
        with server:
            while attempt.response is None and not attempt.stop.is_set() and time.monotonic() < attempt.expires:
                server.handle_request()
        if attempt.stop.is_set():
            return
        if attempt.response is None:
            raise OAuthError("MCP OAuth sign-in expired. Start it again in Settings.")
        code, error = attempt.response
        attempt.response = None
        if error:
            return
        with store.locked():
            store.require_generation(attempt.generation)
        payload = _fetch(endpoint, form={"grant_type": "authorization_code", "code": code,
                                         "client_id": client_id, "redirect_uri": redirect,
                                         "code_verifier": verifier, "resource": cfg.resource})
        record = {**_tokens(payload), "issuer": issuer, "token_endpoint": endpoint,
                  "client_id": client_id, "login": secrets.token_urlsafe(18), "generation": attempt.generation}
        with _guard:
            if not attempt.stop.is_set():
                with store.locked():
                    store.write(record)
    except OAuthError as exc:
        error = str(exc)
    except OSError:
        error = "MCP OAuth sign-in could not be completed locally."
    finally:
        with _guard:
            attempt.state, attempt.response = "", None
            attempt.done, attempt.error = True, error


def start(name: str, cfg: Config, protocol: str) -> dict:
    store = cfg.store(name)
    with _guard, store.locked(create=True):
        previous = _current_attempt(store)
        if previous is not None and not previous.done:
            raise OAuthError("MCP OAuth sign-in is already in progress.")
        if sum(not previous.done for previous in _attempts.values()) >= 8:
            raise OAuthError("Too many MCP OAuth sign-ins are in progress.")
        if len(_attempts) >= 32:
            del _attempts[next(k for k, previous in _attempts.items() if previous.done)]
        attempt = _Attempt(store.generation())
        _attempts[str(store.path)] = attempt
    server = None
    try:
        metadata, issuer, scopes = _discover(cfg, protocol)
        server = _Loopback(attempt, issuer, metadata.get("authorization_response_iss_parameter_supported") is True)
        redirect = f"http://127.0.0.1:{server.server_port}{_CALLBACK}"
        client_id = cfg.client_id
        if client_id is None:
            if not metadata.get("registration_endpoint"):
                raise OAuthError("Set a public MCP OAuth client ID; the issuer does not offer client registration.")
            grants = ["authorization_code"]
            if ("grant_types_supported" not in metadata
                    or _supported(metadata, "grant_types_supported", "refresh_token")):
                grants.append("refresh_token")
            registered = _fetch(_pinned(metadata["registration_endpoint"], issuer), registration={
                "client_name": "Freehand", "redirect_uris": [redirect], "grant_types": grants,
                "response_types": ["code"], "token_endpoint_auth_method": "none",
            })
            client_id = registered.get("client_id")
            if not _public_id(client_id) or registered.get("token_endpoint_auth_method", "none") != "none":
                raise OAuthError("The issuer did not register a public MCP OAuth client.")
        verifier = secrets.token_urlsafe(64)
        challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
        query = {"client_id": client_id, "response_type": "code", "redirect_uri": redirect,
                 "state": attempt.state, "code_challenge": challenge, "code_challenge_method": "S256",
                 "resource": cfg.resource}
        if scopes:
            query["scope"] = " ".join(scopes)
        with _guard, store.locked():
            if attempt.stop.is_set():
                raise OAuthError("MCP OAuth sign-in was cancelled.")
            store.require_generation(attempt.generation)
            attempt.expires = time.monotonic() + _BROWSER_TIMEOUT
            threading.Thread(target=_complete, name="mcp-oauth-callback", daemon=True, args=(
                attempt, server, store, cfg, issuer, metadata["token_endpoint"], client_id, redirect, verifier,
            )).start()
        return {"state": "pending", "authorization_url": metadata["authorization_endpoint"] + "?" +
                urlparse.urlencode(query)}
    except (OAuthError, OSError, RuntimeError) as exc:
        if server is not None:
            server.server_close()
        error = str(exc) if isinstance(exc, OAuthError) else "The local MCP OAuth callback could not be started."
        with _guard:
            attempt.state = ""
            attempt.done, attempt.error = True, error
        raise OAuthError(error) from None


def status(name: str, cfg: Config) -> dict:
    store = cfg.store(name)
    if store.exists():
        with _guard, store.locked():
            attempt = _current_attempt(store)
            if attempt is not None:
                if not attempt.done:
                    return {"state": "pending"}
                if attempt.error:
                    return {"state": "error", "error": attempt.error}
            record = _saved(store, cfg)
        if record and (_fresh(record) or record.get("refresh_token")):
            return {"state": "signed_in"}
    return {"state": "sign_in_required"}


def sign_out(name: str, cfg: Config) -> dict:
    store = cfg.store(name)
    with _guard, store.locked(create=True):
        store.invalidate()
        attempt = _attempts.pop(str(store.path), None)
        if attempt is not None:
            attempt.stop.set()
    return {"state": "sign_in_required"}
