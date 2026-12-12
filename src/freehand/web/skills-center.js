(() => {
  const endpoint = "/api/skills-center";
  const pageSize = 25;
  const labels = { active: "Active", inactive: "Available", local: "Existing local copy",
    modified: "Edited locally", missing: "Local copy missing" };

  function element(tag, text, className) {
    const node = document.createElement(tag);
    if (text) node.textContent = text;
    if (className) node.className = className;
    return node;
  }

  function button(text, handler) {
    const node = element("button", text, "btn");
    node.type = "button";
    node.addEventListener("click", handler);
    return node;
  }

  function mount(pane, api) {
    const center = element("section", "", "skills-center");
    center.setAttribute("aria-label", "Codex Skills Center");
    const controls = element("div", "", "skills-center-controls");
    const search = element("input");
    search.type = "search";
    search.placeholder = "Search Codex skills";
    search.setAttribute("aria-label", search.placeholder);
    const filter = element("select");
    filter.setAttribute("aria-label", "Skill status");
    for (const [value, title] of [["all", "All skills"], ["active", "Active imports"], ["inactive", "Available"]]) {
      const option = element("option", title);
      option.value = value;
      filter.append(option);
    }
    const scan = button("Scan Codex", () => update({ action: "scan" }, scan));
    controls.append(search, filter, scan);
    const status = element("p", "", "skills-center-status");
    status.setAttribute("role", "status");
    const message = element("p", "", "skills-center-status");
    message.setAttribute("role", "alert");
    const results = element("ul", "", "skills-center-list");
    const more = button("Show more", () => { limit += pageSize; draw(); });
    more.hidden = true;
    center.append(element("h3", "Codex Skills Center"),
      element("p", "Activate a skill to use it as a slash command. Imports stay out of ordinary prompts."),
      controls, message, status, results, more);
    pane.append(center);

    let catalog, busy = false, limit = pageSize;
    const drafts = new Map();
    function row(skill) {
      const entry = element("li", "", "skills-center-row");
      const heading = element("div", "", "skills-center-heading");
      heading.append(element("strong", skill.name));
      if (skill.alias) heading.append(element("code", "/" + skill.alias));
      const state = skill.available ? labels[skill.status] : labels[skill.status] + " · Missing from Codex";
      heading.append(element("span", [state, skill.origin].filter(Boolean).join(" · "), "skills-center-status"));
      entry.append(heading);
      if (skill.description) entry.append(element("p", skill.description));
      const actions = element("div", "", "skills-center-controls");
      function action(label, name, alias) {
        const control = button(label, () => {
          const request = { action: name, id: skill.id };
          if (alias && alias.value.trim()) request.alias = alias.value.trim();
          update(request, control);
        });
        control.disabled = busy;
        actions.append(control);
      }
      if (skill.status === "active") {
        if (skill.available) action("Sync", "sync");
        action("Deactivate", "deactivate");
      } else if (["inactive", "missing"].includes(skill.status) && skill.available) {
        const alias = element("input");
        alias.type = "text";
        alias.maxLength = 40;
        alias.placeholder = "Alias (optional)";
        alias.setAttribute("aria-label", "Alias for " + skill.name);
        alias.value = drafts.get(skill.id) ?? skill.alias;
        alias.addEventListener("input", () => drafts.set(skill.id, alias.value));
        actions.append(alias);
        action(skill.status === "missing" ? "Restore" : "Activate", "activate", alias);
      } else if (skill.status === "missing") {
        action("Clear activation", "deactivate");
      }
      if (actions.childElementCount) entry.append(actions);
      return entry;
    }

    function draw() {
      if (!catalog) return;
      scan.textContent = catalog.scanned ? "Refresh Codex catalog" : "Scan Codex";
      const words = search.value.toLowerCase().trim().split(/\s+/);
      const matches = catalog.skills.filter((skill) => {
        const text = [skill.name, skill.alias, skill.description, skill.origin].join(" ").toLowerCase();
        return (filter.value === "all" || (filter.value === "active" && skill.status === "active") ||
          (filter.value === "inactive" && skill.available && ["inactive", "missing"].includes(skill.status))) &&
          words.every((word) => text.includes(word));
      });
      results.replaceChildren(...matches.slice(0, limit).map(row));
      more.hidden = matches.length <= limit;
      status.textContent = catalog.scanned ? matches.length + " of " + catalog.skills.length + " skills" +
        (catalog.errors ? " · Codex reported " + catalog.errors + " discovery errors" : "") :
        "Scan to find skills available from your local Codex installation.";
    }

    async function update(request, control) {
      if (busy) return;
      busy = true;
      center.setAttribute("aria-busy", "true");
      center.querySelectorAll("button").forEach((node) => { node.disabled = true; });
      message.textContent = "";
      if (!request) status.textContent = "Loading skills…";
      if (request?.action === "scan") status.textContent = "Scanning Codex…";
      const focused = control && document.activeElement === control;
      const position = control?.closest("li");
      const index = position ? Array.from(results.children).indexOf(position) : -1;
      try {
        catalog = await api(endpoint, request);
        if (request?.id) drafts.delete(request.id);
      } catch (error) {
        message.textContent = error.message;
        if (!catalog) status.textContent = "";
      } finally {
        busy = false;
        center.removeAttribute("aria-busy");
        center.querySelectorAll("button").forEach((node) => { node.disabled = false; });
        draw();
        if (focused && index >= 0 && document.activeElement === document.body) {
          (results.children[index]?.querySelector("button") || search).focus();
        }
      }
    }

    function refine() { limit = pageSize; draw(); }
    search.addEventListener("input", refine);
    filter.addEventListener("change", refine);
    void update();
  }

  window.SkillsCenter = { mount };
})();
