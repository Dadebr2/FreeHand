(() => {
  "use strict";
  const number = new Intl.NumberFormat(undefined, { maximumFractionDigits: 1 });
  const percent = new Intl.NumberFormat(undefined, { style: "percent", maximumFractionDigits: 1 });
  const currency = new Intl.NumberFormat(undefined,
    { style: "currency", currency: "USD", maximumFractionDigits: 6 });
  const unavailable = "—";
  const n = value => Number.isFinite(value) ? number.format(value) : unavailable;
  const p = value => Number.isFinite(value) ? percent.format(value) : unavailable;
  const speed = value => Number.isFinite(value) ? n(value) + " tok/s" : unavailable;
  const cost = usage => Number.isFinite(usage.cost_usd)
    ? currency.format(usage.cost_usd) + (usage.cost_complete ? "" : " (partial)") : unavailable;
  const sessionURL = id => "/api/sessions/" + encodeURIComponent(id) + "/insights";
  let session, state, api, meter, modal, title, subtitle, toolbar, body, request = 0;

  function element(tag, className, text) {
    const out = document.createElement(tag);
    if (className) out.className = className;
    if (text !== undefined) out.textContent = text;
    return out;
  }

  function button(text, onClick, kind = "") {
    const out = element("button", "ins-btn " + kind, text);
    out.type = "button";
    out.addEventListener("click", onClick);
    return out;
  }

  function contextText(used, window) {
    if (!(used > 0)) return "Awaiting first measured call";
    if (!(window > 0)) return n(used) + " tokens · limit unknown";
    return n(used) + " / " + n(window) + " tokens · " + p(used / window);
  }

  function update(id, live, send) {
    api = send || api;
    session = id;
    state = live;
    const host = document.getElementById("insights-context");
    if (!host) return;
    host.hidden = !id;
    if (!id) return;
    if (!meter || meter.control.parentNode !== host) {
      const control = button("", () => openSession(), "ins-meter");
      const label = element("strong", "", "Context");
      const rail = element("progress", "ins-rail");
      rail.max = 1;
      rail.setAttribute("aria-hidden", "true");
      const value = element("span", "ins-meter-value");
      control.append(label, rail, value);
      host.replaceChildren(control);
      meter = { control, rail, value };
    }
    const used = live?.context_tokens, window = live?.context_window;
    const known = used > 0 && window > 0;
    meter.rail.hidden = !known;
    if (known) meter.rail.value = Math.min(1, used / window);
    meter.control.classList.toggle("ins-near-limit", known && used / window >= 0.85);
    const caption = contextText(used, window);
    meter.value.textContent = caption;
    meter.control.setAttribute("aria-label", "Open session insights: " + caption);
  }

  function surface() {
    if (modal) return;
    modal = element("dialog", "ins-dialog");
    modal.setAttribute("aria-labelledby", "insights-title");
    title = element("h2");
    title.id = "insights-title";
    subtitle = element("p", "ins-subtitle");
    const eyebrow = element("p", "ins-eyebrow", "FREEHAND / INSIGHTS");
    const intro = element("div");
    intro.append(eyebrow, title, subtitle);
    const close = button("×", () => modal.close(), "ins-close");
    close.setAttribute("aria-label", "Close insights");
    close.setAttribute("autofocus", "");
    const header = element("header", "ins-header");
    header.append(intro, close);
    toolbar = element("div", "ins-toolbar");
    body = element("div", "ins-body");
    body.setAttribute("aria-live", "polite");
    modal.append(header, toolbar, body);
    document.body.append(modal);
  }

  function open(heading, desc, actions) {
    surface();
    title.textContent = heading;
    subtitle.textContent = desc;
    toolbar.replaceChildren(...actions);
    if (!modal.open) modal.showModal();
  }

  async function load(url, draw, retry) {
    const ticket = ++request;
    body.replaceChildren(element("p", "ins-notice", "Loading insights…"));
    try {
      const data = await api(url);
      if (ticket === request && modal.open) draw(data);
    } catch {
      if (ticket === request && modal.open) {
        const error = element("div", "ins-notice");
        error.append(element("p", "", "Insights could not be loaded."), button("Try again", retry));
        body.replaceChildren(error);
      }
    }
  }

  function figures(usage, extra = []) {
    const grid = element("dl", "ins-figures");
    for (const [label, value, hint] of [
      ["Cost estimate", cost(usage), "USD · based on recorded prices"],
      ["Output rate", speed(usage.output_tokens_per_second), "End to end · timed calls with output"],
      ["Input cache hit", p(usage.cache_hit_rate), n(usage.cached_tokens) + " cached input tokens"],
      ["Model calls", n(usage.model_calls), n(usage.input_tokens) + " input · " + n(usage.output_tokens) + " output"],
      ...extra
    ]) {
      const card = element("div", "ins-card");
      const count = element("dd", "", value);
      if (hint) count.append(element("small", "", hint));
      card.append(element("dt", "", label), count);
      grid.append(card);
    }
    return grid;
  }

  function timestamp(at) {
    const date = new Date(at * 1000);
    return at && Number.isFinite(date.getTime()) ? date.toLocaleString() : "";
  }

  function listEdits(data, id) {
    const section = element("section", "ins-section");
    section.append(element("h3", "", "Context edits"));
    if (!data.edits.length) {
      section.append(element("p", "ins-notice", "No context edit details were recorded for this session."));
      return section;
    }
    const list = element("ol", "ins-edits");
    for (const row of data.edits) {
      const entry = element("li");
      const choose = button("", () => openEdit(id, row.id), "ins-edit");
      const label = ["Edit " + row.id, row.turn ? "Turn " + row.turn : "", row.phase, timestamp(row.at)]
        .filter(Boolean).join(" · ");
      choose.append(element("span", "", label), element("span", "ins-delta",
        "−" + n(row.removed) + " removed · +" + n(row.added) + " added"));
      entry.append(choose);
      list.append(entry);
    }
    section.append(list);
    if (data.edits.length < data.edit_count) {
      section.append(element("p", "ins-note", "Showing the latest " + data.edits.length + " edits."));
    }
    return section;
  }

  function openSession(id = session, editsOnly = false) {
    if (!id || !api) return;
    open(editsOnly ? "Context edits" : "Session insights", "Usage and context recorded for this conversation.", [
      button(editsOnly ? "Session overview" : "Context edits", () => openSession(id, !editsOnly)),
      button("Usage dashboard", () => openDashboard())
    ]);
    load(sessionURL(id), data => {
      if (editsOnly) {
        body.replaceChildren(listEdits(data, id));
        return;
      }
      const live = id === session ? state : null;
      const used = live?.context_tokens ?? data.context.used_tokens;
      const window = live?.context_window ?? data.context.window_tokens;
      body.replaceChildren(figures(data.usage, [
        ["Context at last call", contextText(used, window), data.model || ""],
        ["Last output rate", speed(data.usage.last_output_tokens_per_second), "End to end for the latest timed call"],
        ["Cache writes", n(data.usage.cache_write_tokens), "Input tokens written to cache"],
        ["Reasoning", n(data.usage.reasoning_tokens), "Reported reasoning tokens"]
      ]));
      const rows = Object.entries(data.breakdown || {}).filter(([, count]) => count > 0);
      if (rows.length) {
        body.append(element("p", "ins-note", "Estimated tokens in current history · " +
          rows.map(([key, count]) => key + " ≈ " + n(count)).join(" · ")));
      }
      body.append(listEdits(data, id));
    }, () => openSession(id, editsOnly));
  }

  function openEdit(id, editID) {
    open("Context edit " + editID, "Preview of items removed from or added to context.", [
      button("← All edits", () => openSession(id, true))
    ]);
    load(sessionURL(id) + "?edit=" + editID, data => {
      const edit = data.edit;
      if (!edit) {
        body.replaceChildren(element("p", "ins-notice", "This context edit is no longer available."));
        return;
      }
      const columns = element("div", "ins-changes");
      for (const [key, label] of [["removed", "Removed"], ["added", "Added"]]) {
        const section = element("section", "ins-change ins-" + key);
        const items = edit[key + "_items"];
        section.append(element("h3", "", label + " · " + n(edit[key])));
        if (!items.length) section.append(element("p", "ins-note", "No items."));
        for (const item of items) {
          const card = element("article", "ins-preview");
          const kind = element("strong", "", item.kind);
          kind.dataset.i18nIgnore = "";
          const noPreview = "No text preview for this item.";
          card.append(kind, element("pre", "", item.text ? item.text + (item.clipped ? "…" : "")
            : window.freehandTranslate?.(noPreview) ?? noPreview));
          section.append(card);
        }
        if (items.length < edit[key]) section.append(element("p", "ins-note", "Showing " + items.length + " items."));
        columns.append(section);
      }
      body.replaceChildren(element("p", "ins-note", n(edit.after) + " items remained in context after this edit."),
        columns);
    }, () => openEdit(id, editID));
  }

  function openDashboard(send, days = 7) {
    if (typeof send === "function") api = send;
    if (!api) return;
    const range = element("select", "ins-select");
    range.setAttribute("aria-label", "Usage period");
    for (const [value, label] of [[7, "Last 7 days"], [30, "Last 30 days"], [90, "Last 90 days"], [0, "All time"]]) {
      const option = element("option", "", label);
      option.value = value;
      option.selected = value === days;
      range.append(option);
    }
    range.addEventListener("change", () => {
      openDashboard(api, Number(range.value));
      toolbar.querySelector("select").focus();
    });
    open("Usage dashboard", "Recorded model calls across local Freehand sessions.",
      session ? [range, button("Current session", () => openSession())] : [range]);
    load("/api/insights?days=" + days, data => {
      body.replaceChildren(figures(data.usage, [["Sessions", n(data.sessions), "With calls in this period"]]));
      if (!data.rows.length) {
        body.append(element("p", "ins-notice", "No recorded usage in this period."));
        return;
      }
      const section = element("section", "ins-section");
      section.append(element("h3", "", "Sessions by token usage"));
      const scroll = element("div", "ins-table-scroll");
      const table = element("table", "ins-table");
      const head = table.createTHead().insertRow();
      for (const label of ["Session", "Tokens", "Cache hit", "Rate", "Cost estimate"]) {
        const cell = element("th", "", label);
        cell.scope = "col";
        head.append(cell);
      }
      const rows = table.createTBody();
      for (const row of data.rows) {
        const tr = rows.insertRow();
        const label = button(row.model || "Unknown model", () => openSession(row.id), "ins-link");
        label.title = row.id;
        const id = element("small", "", row.id);
        id.dataset.i18nIgnore = "";
        if (row.model) label.dataset.i18nIgnore = "";
        tr.insertCell().append(label, id);
        for (const value of [n(row.input_tokens + row.output_tokens), p(row.cache_hit_rate),
          speed(row.output_tokens_per_second), cost(row)]) tr.insertCell().textContent = value;
      }
      scroll.append(table);
      section.append(scroll);
      if (data.rows.length < data.sessions) {
        section.append(element("p", "ins-note", "Showing the " + data.rows.length + " sessions with the most tokens."));
      }
      body.append(section);
    }, () => openDashboard(api, days));
  }

  window.FreehandInsights = { update, openDashboard, openSession };
})();
