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

  const ptBR = {
    "User / global": "Usuário / global",
    "Project": "Projeto",
    "This conversation": "Esta conversa",
    "Saved notes": "Notas salvas",
    "Proposals": "Propostas",
    "History search": "Busca no histórico",
    "Settings": "Configurações",
    "No local T3 history database was found.": "Nenhum banco de dados local do histórico do T3 foi encontrado.",
    "This T3 database layout is unsupported.": "O formato deste banco de dados do T3 não é compatível.",
    "T3 history could not be read. Try again with T3 closed.":
      "Não foi possível ler o histórico do T3. Feche o T3 e tente novamente.",
    "T3 history may be incomplete. Close T3 or try a narrower query.":
      "O histórico do T3 pode estar incompleto. Feche o T3 ou refine a busca.",
    "Memory Center": "Central de Memória",
    "Loading local memory…": "Carregando a memória local…",
    "Memory Center sections": "Seções da Central de Memória",
    "Close": "Fechar",
    "FREEHAND · LOCAL PROFILE": "FREEHAND · PERFIL LOCAL",
    "Working…": "Aguarde…",
    "Could not complete the memory request.": "Não foi possível concluir a operação de memória.",
    "Edit": "Editar",
    "Note": "Nota",
    "Scope": "Escopo",
    "Save changes": "Salvar alterações",
    "Note updated.": "Nota atualizada.",
    "Cancel": "Cancelar",
    "Delete": "Excluir",
    "Delete note": "Excluir nota",
    "Note deleted.": "Nota excluída.",
    "Permanently delete this note?": "Excluir esta nota permanentemente?",
    "What should Freehand remember?": "O que o Freehand deve lembrar?",
    "Save note": "Salvar nota",
    "Note saved.": "Nota salva.",
    "Add a note": "Adicionar nota",
    "Save a preference or project detail. Keep credentials out of notes.":
      "Salve uma preferência ou um detalhe do projeto. Não inclua credenciais nas notas.",
    "All available scopes": "Todos os escopos disponíveis",
    "Find notes": "Buscar notas",
    "Filter notes": "Filtrar notas",
    "No notes match these filters.": "Nenhuma nota corresponde aos filtros.",
    "Show more notes": "Mostrar mais notas",
    "Retrieved note text": "Texto das notas recuperadas",
    "Preview and copy the note block for use in a message.":
      "Confira o bloco de notas e copie o texto para usar em uma mensagem.",
    "Select and copy the notes you want to use.": "Selecione e copie as notas que deseja usar.",
    "No notes retrieved.": "Nenhuma nota recuperada.",
    "What do you want to recall?": "O que você quer recuperar?",
    "Preview matching notes": "Ver notas correspondentes",
    "Manual retrieval": "Recuperação manual",
    "Learning proposals": "Propostas de aprendizado",
    "Review, edit and choose where each suggestion belongs.": "Revise, edite e escolha onde salvar cada sugestão.",
    "Learning is off. Enable it in Settings when you want suggestions.":
      "O aprendizado está desativado. Ative-o nas configurações para receber sugestões.",
    "Open settings": "Abrir configurações",
    "No proposals here. Try “Remember that…” in this conversation and reopen this panel.":
      "Nenhuma proposta. Experimente dizer “Lembre que…” nesta conversa e reabra o painel.",
    "Proposal saved.": "Proposta salva.",
    "Proposed note": "Nota proposta",
    "Confirm and save": "Confirmar e salvar",
    "Dismiss": "Descartar",
    "Proposal dismissed.": "Proposta descartada.",
    "Include local T3 Code history": "Incluir o histórico local do T3 Code",
    "Search conversation text in the selected scope, privately on this device.":
      "Busque no texto das conversas do escopo selecionado. A busca é local e privada.",
    "T3 search is available for user and project scopes.":
      "A busca no T3 está disponível nos escopos de usuário e de projeto.",
    "No matching messages.": "Nenhuma mensagem encontrada.",
    "Some history was skipped because it exceeded search limits or could not be verified.":
      "Parte do histórico excedeu os limites da busca ou não pôde ser verificada.",
    "User": "Usuário",
    "Assistant": "Assistente",
    "Words to search": "Palavras para buscar",
    "Search history": "Buscar no histórico",
    "Conversation history": "Histórico de conversas",
    "Automatic on first message": "Automática na primeira mensagem",
    "Manual preview only": "Somente consulta manual",
    "Off · never retrieve": "Desativada · nunca recuperar",
    "Retrieval mode": "Modo de recuperação",
    "Context limit (characters)": "Limite de contexto (caracteres)",
    "Propose notes from explicit requests to remember": "Propor notas quando houver um pedido explícito para lembrar",
    "Proposals stay in memory until you confirm them. Turning learning or retrieval off clears proposals.":
      "As propostas ficam na memória até a confirmação. Desativar o aprendizado ou a recuperação as descarta.",
    "Use local embeddings when available": "Usar embeddings locais quando disponíveis",
    "Local vector file detected. If it cannot be used, retrieval falls back to words.":
      "Arquivo local de vetores detectado. Se ele não puder ser usado, a recuperação será por palavras.",
    "Retrieval can match words offline. A compatible local vector file can add similar meanings.":
      "A recuperação busca palavras sem conexão com a internet. Um "
      + "arquivo local de vetores compatível permite buscar por significado.",
    "Save settings": "Salvar configurações",
    "No settings changed.": "Nenhuma configuração foi alterada.",
    "Memory settings saved.": "Configurações de memória salvas.",
    "Profile settings": "Configurações do perfil",
    "These settings apply across your Freehand profile.":
      "Estas configurações valem para todo o seu perfil no Freehand.",
    "Reload settings": "Recarregar configurações",
    "Current memory settings loaded.": "Configurações de memória atuais carregadas.",
    // Match known server messages exactly; keep other diagnostics verbatim.
    "Memory settings changed or this panel is outdated. Reload settings and review before saving.":
      "As configurações de memória mudaram ou o painel está "
      + "desatualizado. Recarregue e revise as configurações antes de salvar.",
    "This note changed. Refresh the list and try again.": "Esta nota foi alterada. Atualize a lista e tente novamente.",
    "An identical note already exists in that scope.": "Já existe uma nota idêntica nesse escopo.",
    "This learning proposal has expired or is unavailable.": "A proposta de aprendizado expirou ou está indisponível.",
    "Note not found in this conversation's scopes.": "A nota não foi encontrada nos escopos desta conversa.",
    "That scope is unavailable in this conversation.": "Esse escopo não está disponível nesta conversa.",
    "T3 is available only for project and user history.":
      "O T3 está disponível apenas no histórico de projeto e de usuário.",
    "Local memory is unavailable. Check the Freehand profile and try again.":
      "A memória local está indisponível. Verifique o perfil do Freehand e tente novamente.",
  };

  function open(sid, api) {
    const pt = document.documentElement.lang.startsWith("pt");
    const t = text => pt && Object.hasOwn(ptBR, text) ? ptBR[text] : text;
    if (dialog?.open) dialog.close();
    const view = node("dialog", undefined, "fh-memory-center");
    dialog = view;
    // This dialog localizes its own controls; the global translator must skip its data.
    view.setAttribute("data-i18n-ignore", "");
    const title = Object.assign(node("h2", t("Memory Center")), { id: "fh-memory-center-title" });
    view.setAttribute("aria-labelledby", title.id);
    const pane = node("div", undefined, "fh-mc-pane");
    const status = node("p", t("Loading local memory…"), "fh-mc-status");
    status.setAttribute("role", "status");
    const nav = node("nav");
    nav.setAttribute("aria-label", t("Memory Center sections"));
    const close = button(t("Close"), () => view.close());
    view.append(append(node("header"), append(node("div"), node("p", t("FREEHAND · LOCAL PROFILE")), title), close),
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
    const scopes = () => Object.entries(scopeNames)
      .filter(([key]) => key !== "project" || data.project).map(([key, label]) => [key, t(label)]);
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
      report(t("Working…"));
      try {
        await job();
        if (view.open) report(success);
      } catch (error) {
        if (view.open) report(t(error?.message || "Could not complete the memory request."), true);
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
      const part = button(t(label), () => change(key));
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
      const heading = row(node("strong", t(scopeNames[note.scope])), node("small", "#" + note.id));
      const original = { id: note.id, expected_body: note.body, expected_scope: note.scope };
      const summary = () => {
        const edit = button(t("Edit"), () => {
          const body = textarea(note.body), scope = scopePicker(note.scope);
          const editor = form([field(t("Note"), body), field(t("Scope"), scope)], t("Save changes"),
            () => act(async () => {
              await send("save", { ...original, body: body.value, scope: scope.value });
              await refresh();
            }, t("Note updated.")));
          card.replaceChildren(heading, editor, button(t("Cancel"), summary));
          body.focus();
        });
        const remove = button(t("Delete"), () => {
          const confirm = button(t("Delete note"), () => act(async () => {
            await send("delete", original);
            await refresh();
          }, t("Note deleted.")), "fh-mc-danger");
          card.replaceChildren(heading, node("p", note.body, "fh-mc-body"),
            muted(t("Permanently delete this note?")), row(confirm, button(t("Cancel"), summary)));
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
      const editor = form([field(t("What should Freehand remember?"), body), field(t("Scope"), scope)],
        t("Save note"), () => act(async () => {
          await send("save", { body: body.value, scope: scope.value });
          noteQuery = "";
          noteScope = "all";
          await refresh();
        }, t("Note saved.")));
      pane.append(append(section(t("Add a note")),
        muted(t("Save a preference or project detail. Keep credentials out of notes.")), editor));
      const filter = input("search", 300);
      filter.value = noteQuery;
      const selected = select([["all", t("All available scopes")], ...scopes()], noteScope);
      const list = node("div", undefined, "fh-mc-list");
      const filters = [row(field(t("Find notes"), filter), field(t("Scope"), selected))];
      const gallery = append(section(t("Saved notes")), form(filters,
        t("Filter notes"), () => act(async () => {
          noteQuery = filter.value;
          noteScope = selected.value;
          await refresh();
        })), list);
      if (!data.notes.length) list.append(muted(t("No notes match these filters.")));
      for (const note of data.notes) noteCard(note, list);
      let before = data.before;
      if (before) {
        const more = button(t("Show more notes"), () => act(async () => {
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
      preview.setAttribute("aria-label", t("Retrieved note text"));
      const hint = muted(t("Preview and copy the note block for use in a message."));
      q.required = true;
      const retrieve = () => act(async () => {
        const result = await send("retrieve", { query: q.value });
        preview.value = result.context;
        preview.hidden = !result.context;
        hint.textContent = result.context ? t("Select and copy the notes you want to use.") : t("No notes retrieved.");
      });
      const retrieval = form([field(t("What do you want to recall?"), q)], t("Preview matching notes"), retrieve);
      pane.append(gallery, append(section(t("Manual retrieval")), hint, retrieval, preview));
    }
    function proposals() {
      const group = append(section(t("Learning proposals")),
        muted(t("Review, edit and choose where each suggestion belongs.")));
      if (!data.settings.learning || data.settings.mode === "off") {
        group.append(muted(t("Learning is off. Enable it in Settings when you want suggestions.")),
          button(t("Open settings"), () => change("settings")));
      } else if (!data.proposals.length) {
        group.append(muted(t("No proposals here. Try “Remember that…” in this conversation and reopen this panel.")));
      }
      for (const proposal of data.proposals) {
        const body = textarea(proposal.body), scope = scopePicker(defaultScope());
        body.required = true;
        const confirm = () => act(async () => {
          await send("confirm", { proposal: proposal.id, body: body.value, scope: scope.value });
          await refresh();
        }, t("Proposal saved."));
        const editor = form([field(t("Proposed note"), body), field(t("Scope"), scope)],
          t("Confirm and save"), confirm);
        const dismiss = button(t("Dismiss"), () => act(async () => {
          await send("dismiss", { proposal: proposal.id });
          await refresh();
        }, t("Proposal dismissed.")));
        group.append(append(node("article", undefined, "fh-mc-note"), editor, dismiss));
      }
      pane.append(group);
    }
    function history() {
      const q = input("search", 300), selected = scopePicker(defaultScope()), t3 = input("checkbox", 1);
      q.required = true;
      const include = field(t("Include local T3 Code history"), t3);
      const explain = muted(t("Search conversation text in the selected scope, privately on this device."));
      const results = node("div", undefined, "fh-mc-list");
      function toggleT3() {
        t3.disabled = selected.value === "session";
        if (t3.disabled) t3.checked = false;
        include.title = t3.disabled ? t("T3 search is available for user and project scopes.") : "";
      }
      selected.onchange = toggleT3;
      toggleT3();
      const loadResults = () => act(async () => {
        const data = await send("history", { query: q.value, scope: selected.value, t3: t3.checked });
        results.replaceChildren();
        const count = data.results.length;
        const summary = count ? count + (pt ? (count === 1 ? " mensagem encontrada" : " mensagens encontradas")
          : " matching messages") : t("No matching messages.");
        results.append(muted(summary));
        if (Object.hasOwn(t3Notice, data.t3)) results.append(muted(t(t3Notice[data.t3])));
        if (data.partial) {
          const warning = "Some history was skipped because it exceeded search limits or could not be verified.";
          results.append(muted(t(warning)));
        }
        for (const match of data.results) {
          const source = match.source === "t3" ? "T3 Code" : "Freehand";
          const role = t(match.role === "user" ? "User" : "Assistant");
          results.append(append(node("article", undefined, "fh-mc-note"), node("strong", match.title),
            node("small", source + " · " + role + " · " + match.session),
            node("p", match.excerpt, "fh-mc-body")));
        }
      });
      const search = form([row(field(t("Words to search"), q), field(t("Scope"), selected)), include],
        t("Search history"), loadResults);
      pane.append(append(section(t("Conversation history")), explain, search, results));
    }
    function settings() {
      const saved = data.settings;
      const revision = data.settings_revision;
      const mode = select([["auto", t("Automatic on first message")], ["manual", t("Manual preview only")],
        ["off", t("Off · never retrieve")]], saved.mode);
      const budget = Object.assign(input("number", 4), {
        min: 0, max: 1800, step: 1, required: true, value: saved.budget,
      });
      const learning = Object.assign(input("checkbox", 1), { checked: saved.learning });
      const embedding = Object.assign(input("checkbox", 1), { checked: saved.embeddings });
      const learningHint = "Proposals stay in memory until you confirm them. "
        + "Turning learning or retrieval off clears proposals.";
      const embeddingHint = data.embedding_file
        ? "Local vector file detected. If it cannot be used, retrieval falls back to words."
        : "Retrieval can match words offline. A compatible local vector file can add similar meanings.";
      const settingsForm = form([row(field(t("Retrieval mode"), mode), field(t("Context limit (characters)"), budget)),
        field(t("Propose notes from explicit requests to remember"), learning),
        muted(t(learningHint)),
        field(t("Use local embeddings when available"), embedding),
        muted(t(embeddingHint))],
        t("Save settings"), () => {
          const values = { mode: mode.value, budget: budget.valueAsNumber,
            learning: learning.checked, embeddings: embedding.checked };
          const changes = Object.fromEntries(Object.entries(values).filter(([key, value]) => value !== saved[key]));
          if (!Object.keys(changes).length) {
            report(t("No settings changed."));
            return;
          }
          void act(async () => {
            await send("settings", { settings: changes, settings_revision: revision });
            await refresh();
          }, t("Memory settings saved."));
        });
      pane.append(append(section(t("Profile settings")),
        muted(t("These settings apply across your Freehand profile.")), settingsForm,
        button(t("Reload settings"), () => act(refresh, t("Current memory settings loaded.")))));
    }
    void act(refresh);
  }

  window.FreehandMemory = Object.freeze({ open });
})();
