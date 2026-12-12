/* Settings owns where this control is mounted and how the web API is authenticated. */
(() => {
  function mount(container, {name, post, translate = text => text}) {
    const group = document.createElement("div");
    group.className = "mcp-oauth";
    const status = document.createElement("span");
    status.setAttribute("role", "status");
    const start = document.createElement("button");
    const forget = document.createElement("button");
    const link = document.createElement("a");
    start.type = forget.type = "button";
    start.textContent = translate("Sign in");
    link.textContent = translate("Continue to sign in");
    link.target = "_blank";
    link.rel = "noopener noreferrer";
    link.referrerPolicy = "no-referrer";
    group.append(status, start, link, forget);
    container.append(group);

    let timer;
    let disposed = false;
    let active = false;
    let where = "";
    function render(result) {
      const state = result.state;
      group.hidden = state === "disabled";
      start.hidden = !["sign_in_required", "error"].includes(state);
      forget.hidden = !["pending", "signed_in", "error"].includes(state);
      forget.textContent = translate(state === "pending" ? "Cancel sign-in" : "Sign out");
      if (state !== "pending") where = "";
      link.hidden = !where;
      if (where) link.href = where;
      else link.removeAttribute("href");
      const messages = {
        pending: "Waiting for sign-in…",
        signed_in: "Signed in",
        sign_in_required: "Sign-in required",
        error: "MCP OAuth could not complete the request.",
      };
      status.textContent = result.error || translate(messages[state] || "");
      if (state === "pending") timer = setTimeout(() => request("status"), 1250);
    }

    async function request(action) {
      if (active || disposed) return;
      clearTimeout(timer);
      active = start.disabled = forget.disabled = true;
      try {
        const result = await post("/api/mcp/oauth", {name, action});
        if (disposed) return;
        if (action === "start" && result.authorization_url) {
          const url = new URL(result.authorization_url);
          if (url.protocol !== "https:" || url.username || url.password || url.hash) {
            throw new Error("Unexpected authorization URL");
          }
          where = url.href;
        }
        render(result);
      } catch (error) {
        if (!disposed) render({state: "error", error: error.code === "mcp_oauth" ? error.message : undefined});
      } finally {
        active = start.disabled = forget.disabled = false;
      }
    }
    start.addEventListener("click", () => request("start"));
    forget.addEventListener("click", () => request("sign-out"));
    render({state: "loading"});
    request("status");
    return () => {
      disposed = true;
      clearTimeout(timer);
      group.remove();
    };
  }
  window.FreehandMcpOAuth = {mount};
})();
