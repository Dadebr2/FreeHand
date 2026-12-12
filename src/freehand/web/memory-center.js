(() => {
  "use strict";

  const node = (tag, label, classes) => {
    const el = document.createElement(tag);
    if (label !== undefined) el.textContent = label;
    if (classes) el.className = classes;
    return el;
  };
  const append = (parent, ...items) => { parent.append(...items); return parent; };
  const button = (label, fn, classes) => Object.assign(node("button", label, classes), { type: "button", onclick: fn });
  const field = (label, control) => append(node("label"), node("span", label), control);
  const row = (...items) => append(node("div", undefined, "fh-mc-row"), ...items);
  const select = (entries, value) => {
    const el = node("select");
    for (const [key, label] of entries) el.append(Object.assign(node("option", label), { value: key }));
    el.value = value;
    return el;
  };
  const input = (type, maxLength) => Object.assign(node("input"), { type, maxLength, autocomplete: "off" });
  const textarea = body => Object.assign(node("textarea"), { rows: 3, maxLength: 800, value: body || "" });
  const section = title => append(node("section", undefined, "fh-mc-card"), node("h3", title));
  const muted = text => node("p", text, "fh-mc-muted");
  const scopeNames = { user: "User / global", project: "Project", session: "This conversation" };
  const labels = { notes: "Saved notes", learn: "Proposals", search: "History search", settings: "Settings" };
  const t3Notice = {
    missing: "No local T3 history database was found.", unsupported: "This T3 database layout is unsupported.",
    unavailable: "T3 history could not be read. Try again with T3 closed.",
    partial: "T3 history may be incomplete. Close T3 or try a narrower query.",
  };
  let dialog;

  function open(sid, api) {
    if (dialog?.open) dialog.close();
    const view = node("dialog", undefined, "fh-memory-center");
    dialog = view;
    const title = Object.assign(node("h2", "Memory Center"), { id: "fh-memory-center-title" });
    view.setAttribute("aria-labelledby", title.id);
    const pane = node("div", undefined, "fh-mc-pane");
    const status = node("p", "Loading local memory…", "fh-mc-status");
    status.setAttribute("role", "status");
    const nav = node("nav");
    nav.setAttribute("aria-label", "Memory Center sections");
    const close = button("Close", () => view.close());
    view.append(append(node("header"), append(node("div"), node("p", "FREEHAND · LOCAL PROFILE"), title), close),
      nav, pane, status);
    view.addEventListener("close", () => view.remove(), { once: true });
    document.body.append(view);
    view.showModal();

    const endpoint = "/api/sessions/" + encodeURIComponent(sid) + "/memory-center";
    const send = (action, payload = {}) => api(endpoint, { ...payload, action });
    let data, tab = "notes", busy = false;
    let noteQuery = "", noteScope = "all";
    const navButtons = new Map();
    const defaultScope = () => data.project ? "project" : "session";
    const scopes = () => Object.entries(scopeNames).filter(([key]) => key !== "project" || data.project);
    const scopePicker = value => select(scopes(), value);
    const report = (message, error = false) => {
      status.textContent = message;
      status.dataset.error = error ? "true" : "false";
    };
    async function act(job, success = "") {
      if (busy || !view.open) return;
      busy = true;
      pane.inert = nav.inert = true;
      pane.setAttribute("aria-busy", "true");
      report("Working…");
      try {
        await job();
        if (view.open) report(success);
      } catch (error) {
        if (view.open) report(error?.message || "Could not complete the memory request.", true);
      } finally {
        busy = false;
        pane.inert = nav.inert = false;
        pane.setAttribute("aria-busy", "false");
      }
    }
    function form(content, text, submit) {
      const controls = button(text, undefined, "fh-mc-primary");
      controls.type = "submit";
      const el = append(node("form"), ...content, row(controls));
      el.onsubmit = event => { event.preventDefault(); submit(); };
      return el;
    }
    async function refresh() {
      data = await send("overview", { query: noteQuery, scope: noteScope });
      if (view.open) render();
    }
    function change(next) {
      tab = next;
      void act(refresh);
    }
    for (const [key, label] of Object.entries(labels)) {
      const part = button(label, () => change(key));
      nav.append(part);
      navButtons.set(key, part);
    }
    function render() {
      for (const [key, part] of navButtons) part.setAttribute("aria-pressed", String(key === tab));
      pane.replaceChildren();
      if (tab === "notes") notes();
      else if (tab === "learn") proposals();
      else if (tab === "search") history();
      else settings();
    }
    function noteCard(note, list) {
      const card = node("article", undefined, "fh-mc-note");
      const heading = row(node("strong", scopeNames[note.scope]), node("small", "#" + note.id));
      const original = { id: note.id, expected_body: note.body, expected_scope: note.scope };
      const summary = () => {
        const edit = button("Edit", () => {
          const body = textarea(note.body), scope = scopePicker(note.scope);
          const editor = form([field("Note", body), field("Scope", scope)], "Save changes", () => act(async () => {
            await send("save", { ...original, body: body.value, scope: scope.value });
            await refresh();
          }, "Note updated."));
          card.replaceChildren(heading, editor, button("Cancel", summary));
          body.focus();
        });
        const remove = button("Delete", () => {
          const confirm = button("Delete note", () => act(async () => {
            await send("delete", original);
            await refresh();
          }, "Note deleted."), "fh-mc-danger");
          card.replaceChildren(heading, node("p", note.body, "fh-mc-body"),
            muted("Permanently delete this note?"), row(confirm, button("Cancel", summary)));
          confirm.focus();
        });
        card.replaceChildren(heading, node("p", note.body, "fh-mc-body"), row(edit, remove));
      };
      summary();
      list.append(card);
    }
    function notes() {
      const body = textarea(), scope = scopePicker(defaultScope());
      body.required = true;
      const editor = form([field("What should Freehand remember?", body), field("Scope", scope)],
        "Save note", () => act(async () => {
          await send("save", { body: body.value, scope: scope.value });
          noteQuery = "";
          noteScope = "all";
          await refresh();
        }, "Note saved."));
      pane.append(append(section("Add a note"),
        muted("Save a preference or project detail. Keep credentials out of notes."), editor));
      const filter = input("search", 300);
      filter.value = noteQuery;
      const selected = select([["all", "All available scopes"], ...scopes()], noteScope);
      const list = node("div", undefined, "fh-mc-list");
      const gallery = append(section("Saved notes"), form([row(field("Find notes", filter), field("Scope", selected))],
        "Filter notes", () => act(async () => {
          noteQuery = filter.value;
          noteScope = selected.value;
          await refresh();
        })), list);
      if (!data.notes.length) list.append(muted("No notes match these filters."));
      for (const note of data.notes) noteCard(note, list);
      let before = data.before;
      if (before) {
        const more = button("Show more notes", () => act(async () => {
          const next = await send("list", { query: noteQuery, scope: noteScope, before });
          if (!view.open) return;
          for (const note of next.notes) noteCard(note, list);
          before = next.before;
          if (!before) more.remove();
        }));
        gallery.append(more);
      }
      const q = input("search", 300), preview = node("textarea");
      preview.readOnly = true;
      preview.rows = 4;
      preview.hidden = true;
      preview.setAttribute("aria-label", "Retrieved note text");
      const hint = muted("Preview and copy the note block for use in a message.");
      q.required = true;
      const retrieve = () => act(async () => {
        const result = await send("retrieve", { query: q.value });
        preview.value = result.context;
        preview.hidden = !result.context;
        hint.textContent = result.context ? "Select and copy the notes you want to use." : "No notes retrieved.";
      });
      const retrieval = form([field("What do you want to recall?", q)], "Preview matching notes", retrieve);
      pane.append(gallery, append(section("Manual retrieval"), hint, retrieval, preview));
    }
    function proposals() {
      const group = append(section("Learning proposals"),
        muted("Review, edit and choose where each suggestion belongs."));
      if (!data.settings.learning || data.settings.mode === "off") {
        group.append(muted("Learning is off. Enable it in Settings when you want suggestions."),
          button("Open settings", () => change("settings")));
      } else if (!data.proposals.length) {
        group.append(muted('No proposals here. Try “Remember that…” in this conversation and reopen this panel.'));
      }
      for (const proposal of data.proposals) {
        const body = textarea(proposal.body), scope = scopePicker(defaultScope());
        body.required = true;
        const confirm = () => act(async () => {
          await send("confirm", { proposal: proposal.id, body: body.value, scope: scope.value });
          await refresh();
        }, "Proposal saved.");
        const editor = form([field("Proposed note", body), field("Scope", scope)], "Confirm and save", confirm);
        const dismiss = button("Dismiss", () => act(async () => {
          await send("dismiss", { proposal: proposal.id });
          await refresh();
        }, "Proposal dismissed."));
        group.append(append(node("article", undefined, "fh-mc-note"), editor, dismiss));
      }
      pane.append(group);
    }
    function history() {
      const q = input("search", 300), selected = scopePicker(defaultScope()), t3 = input("checkbox", 1);
      q.required = true;
      const include = field("Include local T3 Code history", t3);
      const explain = muted("Search conversation text in the selected scope, privately on this device.");
      const results = node("div", undefined, "fh-mc-list");
      function toggleT3() {
        t3.disabled = selected.value === "session";
        if (t3.disabled) t3.checked = false;
        include.title = t3.disabled ? "T3 search is available for user and project scopes." : "";
      }
      selected.onchange = toggleT3;
      toggleT3();
      const loadResults = () => act(async () => {
        const data = await send("history", { query: q.value, scope: selected.value, t3: t3.checked });
        results.replaceChildren();
        const count = data.results.length;
        results.append(muted(count ? count + " matching messages" : "No matching messages."));
        if (t3Notice[data.t3]) results.append(muted(t3Notice[data.t3]));
        if (data.partial) {
          results.append(muted("Some history was skipped because it exceeded search limits or could not be verified."));
        }
        for (const match of data.results) {
          const source = match.source === "t3" ? "T3 Code" : "Freehand";
          results.append(append(node("article", undefined, "fh-mc-note"), node("strong", match.title),
            node("small", source + " · " + (match.role === "user" ? "User" : "Assistant") + " · " + match.session),
            node("p", match.excerpt, "fh-mc-body")));
        }
      });
      const search = form([row(field("Words to search", q), field("Scope", selected)), include],
        "Search history", loadResults);
      pane.append(append(section("Conversation history"), explain, search, results));
    }
    function settings() {
      const saved = data.settings;
      const revision = data.settings_revision;
      const mode = select([["auto", "Automatic on first message"], ["manual", "Manual preview only"],
        ["off", "Off · never retrieve"]], saved.mode);
      const budget = Object.assign(input("number", 4), {
        min: 0, max: 1800, step: 1, required: true, value: saved.budget,
      });
      const learning = Object.assign(input("checkbox", 1), { checked: saved.learning });
      const embedding = Object.assign(input("checkbox", 1), { checked: saved.embeddings });
      const settingsForm = form([row(field("Retrieval mode", mode), field("Context limit (characters)", budget)),
        field("Propose notes from explicit requests to remember", learning),
        muted("Proposals stay in memory until you confirm them. Turning learning or retrieval off clears proposals."),
        field("Use local embeddings when available", embedding),
        muted(data.embedding_file ? "Local vector file detected. If it cannot be used, retrieval falls back to words."
          : "Retrieval can match words offline. A compatible local vector file can add similar meanings.")],
        "Save settings", () => {
          const values = { mode: mode.value, budget: budget.valueAsNumber,
            learning: learning.checked, embeddings: embedding.checked };
          const changes = Object.fromEntries(Object.entries(values).filter(([key, value]) => value !== saved[key]));
          if (!Object.keys(changes).length) {
            report("No settings changed.");
            return;
          }
          void act(async () => {
            await send("settings", { settings: changes, settings_revision: revision });
            await refresh();
          }, "Memory settings saved.");
        });
      pane.append(append(section("Profile settings"),
        muted("These settings apply across your Freehand profile."), settingsForm,
        button("Reload settings", () => act(refresh, "Current memory settings loaded."))));
    }
    void act(refresh);
  }

  window.FreehandMemory = Object.freeze({ open });
})();
