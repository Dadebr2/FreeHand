# MCP server sign-in with OAuth

FreeHand Community can use OAuth for Streamable HTTP MCP servers. OAuth is specific to the configured server;
it does not change FreeHand's model-provider credentials. Command-based MCP and existing static HTTP headers
continue to work as before.

Enable OAuth on an HTTPS MCP server in your FreeHand settings. For a server that publishes its own OAuth
issuer on the same origin and supports dynamic client registration, the configuration is:

```json
{
  "mcp_servers": {
    "tools": {"url": "https://tools.example/mcp", "oauth": true}
  }
}
```

If the authorization server is on another origin, explicitly set its exact issuer URL. You can also use an
existing public native-app client ID and request particular scopes:

```json
{
  "mcp_servers": {
    "tools": {
      "url": "https://tools.example/mcp",
      "oauth": {
        "issuer": "https://login.example/tenant",
        "client_id": "freehand-public-client",
        "scopes": ["tools:read"]
      }
    }
  }
}
```

In MCP settings, choose **Sign in**, then **Continue to sign in**. Review the issuer and requested permissions
before granting access. Back in FreeHand, wait for **Signed in** before using that MCP server. The browser and
FreeHand must be running on the same machine for the loopback callback. Each sign-in attempt expires after
five minutes. **Sign out** deletes the local credentials and invalidates pending sign-ins and refreshes
for the same configured server across FreeHand processes that share a home. If a request was already sent
to the issuer, FreeHand discards its token response. Revoke access on the provider's side if you also want
to invalidate the upstream grant.

The resource must publish OAuth protected resource metadata. FreeHand checks that its resource identifier
matches the configured URL and that authorization server metadata matches the trusted issuer. The issuer must
advertise PKCE with S256 and accept a public client with an ephemeral loopback redirect. Discovery and the
OAuth endpoints use HTTPS and do not follow redirects. The resource metadata must be on the resource origin,
and the authorization, registration and token endpoints must be on the issuer origin. URLs for these endpoints
cannot include a query, fragment or user credentials. Resource indicators are sent during authorization and
both token grants. When no scopes are configured, FreeHand uses the scopes in the resource's bearer challenge,
if supplied. It does not automatically request additional scopes after sign-in.

Credentials are stored privately in the FreeHand profile. On Windows, the credential records are encrypted
with DPAPI for the current Windows user. On POSIX systems, FreeHand requires a private directory and private
credential files. Refresh tokens, when issued, are used before expiration and after an HTTP 401. FreeHand
can retry initialization and tool listing once after renewal. It leaves the choice to retry a tool call to you.
Tokens are never attached to a redirect or routed through an environment proxy. Do not configure a static
Authorization, Proxy-Authorization, Host or Cookie header for a server using OAuth.

This release supports the authorization code grant with PKCE and refresh tokens, with public client IDs or
dynamic registration. Confidential clients, URI-based client identity documents, device grants, remote callback
relays and incremental authorization are outside this scope.
