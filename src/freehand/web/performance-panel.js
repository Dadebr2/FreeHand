(() => {
  "use strict";
  const MAX_SESSIONS = 24;
  const MAX_MARKS = 160;
  const MAX_JOURNAL_CALLS = 30;
  const bucketMs = 100;
  const sessions = new Map();
  const number = new Intl.NumberFormat("pt-BR", {minimumFractionDigits: 1, maximumFractionDigits: 1});
  const labels = {
    accepted: "Mensagem aceita", model_start: "Chamada ao modelo iniciada",
    first_text: "Primeiro texto recebido", tool_start: "Ferramenta iniciada", tool_end: "Ferramenta encerrada",
    tool_error: "Ferramenta sinalizou falha", compaction_start: "Compactação iniciada",
    compaction_report: "Compactação reportada", checkpoint_changes: "Checkpoint com mudanças reportadas",
    checkpoint_warning: "Aviso do checkpoint", end: "Fim do turno",
  };
  const outcomes = new Map([
    ["replied", "Concluído"], ["done", "Concluído"], ["error", "Erro"], ["interrupted", "Interrompido"],
    ["context_full", "Contexto cheio"], ["stopped_refusal", "Recusa do modelo"],
  ]);
  let active = null;
  let ui;

  function rounded(ms) {
    return Math.round(ms / bucketMs) * bucketMs;
  }

  function seconds(ms, fallback = "Indisponível") {
    if (ms == null) return fallback;
    return ms < bucketMs ? "< 0,1 s" : number.format(ms / 1000) + " s";
  }

  function entryFor(key) {
    const entry = sessions.get(key) || {pending: null, last: null, journal: null, seq: 0, gap: false};
    sessions.delete(key);
    sessions.set(key, entry);
    if (sessions.size > MAX_SESSIONS) {
      for (const id of sessions.keys()) {
        if (id === active) continue;
        sessions.delete(id);
        break;
      }
    }
    return entry;
  }

  function sanitizeJournal(report) {
    if (report == null) return null;
    if (report.status !== "ok" || !Array.isArray(report.modelCalls)) {
      return {status: "unavailable", partial: false, modelCalls: []};
    }
    const modelCalls = [];
    for (const call of report.modelCalls.slice(-MAX_JOURNAL_CALLS)) {
      if (call?.purpose !== "response" && call?.purpose !== "compaction") continue;
      const ms = call.durationMs;
      const durationMs = Number.isSafeInteger(ms) && ms > 0 && ms % bucketMs === 0 ? ms : null;
      modelCalls.push({purpose: call.purpose, durationMs});
    }
    return {status: "ok", partial: report.partial === true || modelCalls.length !== report.modelCalls.length,
      modelCalls};
  }

  function mark(turn, kind, now, durationMs = null) {
    if (turn.timeline.length >= MAX_MARKS) {
      // Keep the first events and one slot for the latest event, including the close.
      turn.timeline.pop();
      turn.omittedMarks++;
    }
    turn.timeline.push({kind, offsetMs: rounded(now - turn.started), durationMs});
    return true;
  }

  function observe(entry, event, now) {
    if (!Number.isSafeInteger(event.seq) || event.seq <= entry.seq) return false;
    entry.seq = event.seq;
    if (event.type === "user" && !event.queued) {
      entry.gap = false;
      entry.pending = {started: now, firstModelMs: null, firstTextMs: null, elapsedMs: null,
        modelCalls: 0, tools: 0, completedTools: 0, toolStarted: null, outcome: null, timeline: [], omittedMarks: 0};
      return mark(entry.pending, "accepted", now);
    }
    const turn = entry.pending;
    if (!turn) return false;
    switch (event.type) {
      case "model_call":
        if (++turn.modelCalls === 1) turn.firstModelMs = rounded(now - turn.started);
        return mark(turn, "model_start", now);
      case "text":
        if (!turn.modelCalls || turn.firstTextMs != null || typeof event.delta !== "string"
            || !/\S/u.test(event.delta)) return false;
        turn.firstTextMs = rounded(now - turn.started);
        return mark(turn, "first_text", now);
      case "tool_start":
        if (!turn.modelCalls) return false;
        turn.tools++;
        turn.toolStarted = now;
        return mark(turn, "tool_start", now);
      case "tool_end": {
        if (turn.toolStarted == null) return false;
        const duration = rounded(now - turn.toolStarted);
        turn.toolStarted = null;
        turn.completedTools++;
        return mark(turn, event.ok === false ? "tool_error" : "tool_end", now, duration);
      }
      case "compaction_start": return mark(turn, "compaction_start", now);
      case "compaction": return mark(turn, "compaction_report", now);
      case "changes": return mark(turn, "checkpoint_changes", now);
      case "snapshot_warning": return mark(turn, "checkpoint_warning", now);
      case "turn_end":
        entry.pending = null;
        if (!turn.modelCalls) return true;
        turn.elapsedMs = rounded(now - turn.started);
        turn.outcome = outcomes.has(event.status) ? event.status : "other";
        entry.last = turn;
        return mark(turn, "end", now);
      case "idle":
      case "external":
        entry.pending = null;
        entry.gap = true;
        return true;
      default: return false;
    }
  }

  function exportData(entry) {
    const turn = entry?.pending || entry?.last;
    return {
      schemaVersion: 1,
      desktop: turn?.modelCalls ? {
        clock: "sse_receipt_monotonic", bucketMs, firstModelMs: turn.firstModelMs, firstTextMs: turn.firstTextMs,
        elapsedMs: turn.elapsedMs, outcome: turn.outcome, modelCallsStarted: turn.modelCalls, toolsStarted: turn.tools,
        toolsEnded: turn.completedTools, omittedMarks: turn.omittedMarks, timeline: turn.timeline,
      } : null,
      journal: entry?.journal?.status === "ok" ? entry.journal : null,
    };
  }

  function el(tag, className, value) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (value != null) node.textContent = value;
    return node;
  }

  function createDialog() {
    const dialog = el("dialog", "fh-perf");
    dialog.setAttribute("lang", "pt-BR");
    dialog.setAttribute("aria-labelledby", "fh-perf-title");
    dialog.setAttribute("aria-describedby", "fh-perf-description");
    const header = el("header", "fh-perf-header");
    const intro = el("div");
    const title = el("h2", "", "Desempenho");
    title.id = "fh-perf-title";
    const description = el("p", "", "Medições da sessão selecionada.");
    description.id = "fh-perf-description";
    intro.append(title, description);
    const close = el("button", "fh-perf-button", "Fechar");
    close.type = "button";
    close.autofocus = true;
    close.addEventListener("click", () => dialog.close());
    header.append(intro, close);
    const body = el("div", "fh-perf-body");
    body.tabIndex = 0;
    body.setAttribute("role", "region");
    body.setAttribute("aria-label", "Medições e cronologia");
    const footer = el("footer", "fh-perf-footer");
    const exportButton = el("button", "fh-perf-button fh-perf-export", "Exportar medidas (JSON)");
    exportButton.type = "button";
    exportButton.addEventListener("click", download);
    footer.append(el("p", "", "O arquivo inclui tempos, contagens, marcos e situação do turno."), exportButton);
    dialog.append(header, body, footer);
    document.body.append(dialog);
    return {dialog, body, exportButton};
  }

  function metric(label, value) {
    const card = el("div", "fh-perf-card");
    card.append(el("dt", "", label), el("dd", "", value));
    return card;
  }

  function renderDesktop(entry, turn) {
    const section = el("section", "fh-perf-section");
    section.append(el("h3", "", "Acompanhamento no desktop"));
    if (entry?.gap) {
      section.append(el("p", "fh-perf-notice", "A observação foi interrompida. O turno incompleto foi descartado."));
    }
    if (!turn) {
      section.append(el("p", "", "Envie uma mensagem nesta sessão para acompanhar um turno ao vivo."));
      return section;
    }
    const status = turn.outcome ? (outcomes.get(turn.outcome) || "Encerrado")
      : turn.modelCalls ? "Em andamento" : "Aguardando chamada ao modelo";
    const overview = el("dl", "fh-perf-metrics");
    overview.append(metric("Espera até chamar o modelo", seconds(turn.firstModelMs, "Aguardando")),
      metric("Até o primeiro texto", seconds(turn.firstTextMs, turn.outcome ? "Não observado" : "Aguardando")),
      metric("Até o fim", seconds(turn.elapsedMs, "Em andamento")),
      metric("Chamadas ao modelo", String(turn.modelCalls)), metric("Ferramentas iniciadas", String(turn.tools)));
    section.append(el("p", "fh-perf-status", status), overview,
      el("p", "fh-perf-note", "Tempos aproximados a partir da aceitação da mensagem, medidos pelo recebimento " +
        "dos eventos do desktop. A ferramenta pode aguardar o checkpoint. " +
        "O fluxo não informa quando o checkpoint começa ou quanto dura."),
      el("h4", "", "Cronologia"));
    const timeline = el("ol", "fh-perf-timeline");
    for (const item of turn.timeline) {
      const row = el("li");
      const duration = item.durationMs == null ? "" : " · intervalo observado " + seconds(item.durationMs);
      const label = labels[item.kind] + duration;
      row.append(el("span", "fh-perf-offset", item.kind === "accepted" ? "0,0 s" : "+ " + seconds(item.offsetMs)),
        el("span", "", label));
      timeline.append(row);
    }
    section.append(timeline);
    if (turn.omittedMarks) section.append(el("p", "fh-perf-note", turn.omittedMarks + " marco(s) omitido(s)."));
    return section;
  }

  function renderJournal(report) {
    const section = el("section", "fh-perf-section fh-perf-journal");
    section.append(el("h3", "", "Latências registradas na sessão"), el("p", "fh-perf-note",
      "O journal pode incluir desktop, CLI e outros clientes. A lista mostra chamadas recentes da sessão."));
    if (report.status !== "ok" || !report.modelCalls.length) {
      section.append(el("p", "", report.status !== "ok" ? "Journal indisponível."
        : "Nenhuma chamada ao modelo no trecho consultado."));
    } else {
      const list = el("ol", "fh-perf-calls");
      for (const call of report.modelCalls) {
        const label = call.purpose === "compaction" ? "Compactação" : "Chamada ao modelo";
        list.append(el("li", "", label + " · " + seconds(call.durationMs)));
      }
      section.append(list);
    }
    if (report.partial) section.append(el("p", "fh-perf-notice", "Leitura parcial do journal."));
    return section;
  }

  function render() {
    if (!ui?.dialog.open) return;
    const entry = sessions.get(active);
    const sections = [renderDesktop(entry, entry?.pending || entry?.last)];
    if (entry?.journal) sections.push(renderJournal(entry.journal));
    const data = exportData(entry);
    ui.exportButton.disabled = !data.desktop && !data.journal?.modelCalls.length;
    ui.body.replaceChildren(...sections);
  }

  function download() {
    const data = exportData(sessions.get(active));
    if (!data.desktop && !data.journal?.modelCalls.length) return;
    const blob = new Blob([JSON.stringify(data, null, 2) + "\n"], {type: "application/json"});
    const url = URL.createObjectURL(blob);
    const link = el("a");
    link.href = url;
    link.download = "freehand-desempenho.json";
    document.body.append(link);
    link.click();
    link.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }

  window.FHPerformance = Object.freeze({
    open() {
      ui ??= createDialog();
      if (!ui.dialog.open) ui.dialog.showModal();
      render();
    },
    update(input) {
      if (!input || typeof input !== "object") return;
      const {sessionKey, event, journal, reset} = input;
      if (input.active === true && sessionKey === null) {
        active = null;
        render();
        return;
      }
      if (typeof sessionKey !== "string" || !sessionKey) return;
      if (input.active === true) active = sessionKey;
      const entry = entryFor(sessionKey);
      let changed = input.active === true;
      if (reset === true) {
        if (entry.pending) entry.gap = true;
        entry.pending = null;
        entry.seq = 0;
        changed = true;
      }
      if (event && observe(entry, event, performance.now())) changed = true;
      if (journal !== undefined) {
        entry.journal = sanitizeJournal(journal);
        changed = true;
      }
      if (changed && sessionKey === active) render();
    },
  });
})();
