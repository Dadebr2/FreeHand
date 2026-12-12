"""Serialize local MCP settings with the same profile lock used by other settings editors."""
from __future__ import annotations

from freehand import mcp, mcp_oauth, session


def save(name, spec, request):
    with session._settings_lock():
        settings = session.read_settings()
        raw = settings.get("mcp_servers")
        entries = dict(raw) if isinstance(raw, dict) else {}
        previous = entries.get(name)
        old = previous if isinstance(previous, dict) else {}
        if spec is not None:
            if "oauth" in request:
                if request["oauth"] is not False:
                    if request["oauth"] is None:
                        raise mcp.McpError("Choose an OAuth configuration or explicitly disable it.")
                    spec["oauth"] = request["oauth"]
            elif "oauth" in old and old.get("url") == spec.get("url") and spec.get("url"):
                spec["oauth"] = old["oauth"]
            try:
                mcp_oauth.config(spec)
            except mcp_oauth.OAuthError as exc:
                raise mcp.McpError(str(exc)) from None
        try:
            prior = mcp_oauth.config(old)
        except mcp_oauth.OAuthError:
            prior = None  # Keep a broken entry removable.
        if prior and (spec is None or mcp_oauth.config(spec) != prior):
            mcp.oauth_action(name, old, "sign-out")
        if spec is None:
            entries.pop(name, None)
        else:
            entries[name] = spec
        settings["mcp_servers"] = entries
        session.write_settings(settings)


def dispatch(name, action):
    spec = mcp.servers(session.read_settings()).get(name)
    if spec is None:
        raise LookupError("Unknown MCP server.")
    result = mcp.oauth_action(name, spec, action)
    if action == "start" and mcp.servers(session.read_settings()).get(name) != spec:
        # A concurrent settings edit can invalidate the endpoint during discovery.
        mcp.oauth_action(name, spec, "sign-out")
        raise mcp.McpError("MCP settings changed. Review the server before signing in again.")
    return result
