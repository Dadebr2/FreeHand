(() => {
  "use strict";
  const labels = {
    title: ["Extensions", "Extensões"], close: ["Close", "Fechar"],
    intro: ["Private skills stay on this computer. By default, run them by typing their slash command.",
      "Skills privadas ficam neste computador. Por padrão, execute-as digitando o comando de barra."],
    private: ["Private skills", "Skills privadas"], choose: ["Select a skill", "Selecione uma skill"],
    new: ["New skill", "Nova skill"],
    reload: ["Reload list", "Recarregar lista"], name: ["Skill name", "Nome da skill"],
    description: ["When this skill is useful", "Quando esta skill é útil"],
    instructions: ["Write the instructions here.", "Escreva as instruções aqui."],
    auto: ["Let the model discover this skill automatically",
      "Permitir que o modelo descubra esta skill automaticamente"],
    preview: ["Review impact", "Revisar impacto"], save: ["Save reviewed skill", "Salvar skill revisada"],
    tokens: ["Estimated tokens", "Tokens estimados"], fileTokens: ["SKILL.md if read", "SKILL.md quando lido"],
    contextTokens: ["Entry in initial context", "Entrada no contexto inicial"],
    window: ["Context window", "Janela de contexto"],
    estimate: ["Estimates use UTF-8 bytes and vary by model. Loaded sessions do not change retroactively.",
      "As estimativas usam bytes UTF-8 e variam por modelo. Sessões já carregadas não mudam retroativamente."],
    sourceSection: ["Import or sync from Codex", "Importar ou sincronizar do Codex"],
    sourceLabel: ["Local bundle directory or .codex-plugin/plugin.json",
      "Diretório do pacote local ou .codex-plugin/plugin.json"],
    sourceHint: ["Only SKILL.md is selected by default. Review each text attachment you want to include.",
      "Por padrão, só o SKILL.md é selecionado. Revise cada anexo de texto que quiser incluir."],
    scan: ["List skills in this bundle", "Listar skills deste pacote"],
    selectSource: ["Bundle skill", "Skill do pacote"],
    empty: ["No compatible skills found.", "Nenhuma skill compatível encontrada."],
    target: ["Private skill name", "Nome da skill privada"], action: ["Operation", "Operação"],
    install: ["Install reviewed skill", "Instalar skill revisada"],
    sync: ["Sync reviewed skill", "Sincronizar skill revisada"],
    installMode: ["Install a new private skill", "Instalar uma nova skill privada"],
    syncMode: ["Sync an existing import", "Sincronizar uma importação existente"],
    origin: ["Original plugin and skill", "Plugin e skill de origem"],
    markdown: ["Markdown to be saved", "Markdown a ser salvo"],
    reviewImport: ["Review import", "Revisar importação"],
    assets: ["Text attachments", "Anexos de texto"], view: ["View file", "Ver arquivo"],
    include: ["Include this attachment", "Incluir este anexo"],
    addAsset: ["Will add", "Será adicionado"], updateAsset: ["Will update", "Será atualizado"],
    keepAsset: ["Will keep local copy", "Manterá a cópia local"],
    omittedAsset: ["Will skip", "Não será copiado"],
    absentAsset: ["Unavailable in source; will keep local copy", "Indisponível na origem; manterá a cópia local"],
    reviewAgain: ["Review the selection before applying.", "Revise a seleção antes de aplicar."],
    none: ["None", "Nenhum"], unchanged: ["Already up to date.", "Já está atualizada."],
    reviewed: ["Preview ready. Apply it when you have finished reviewing.",
      "Prévia pronta. Aplique após concluir a revisão."],
    busy: ["Working…", "Aguarde…"], failed: ["Extensions could not complete the request.",
      "As extensões não conseguiram concluir a solicitação."],
    saved: ["Skill saved.", "Skill salva."], imported: ["Skill installed. Use", "Skill instalada. Use"],
    synced: ["Skill synced. Use", "Skill sincronizada. Use"],
    backup: ["Previous copy saved in the Freehand profile's extensions-recovery folder:",
      "Cópia anterior salva na pasta extensions-recovery do perfil do Freehand:"],
    discard: ["Discard the unsaved skill draft?", "Descartar o rascunho da skill sem salvar?"],
  };
  function el(tag, text) {
    const node = document.createElement(tag);
    if (text !== undefined) node.textContent = text;
    return node;
  }
  function add(parent, ...items) { parent.append(...items); return parent; }
  function option(label, value) { return Object.assign(el("option", label), { value }); }
  function input(maxLength) { return Object.assign(el("input"), { type: "text", maxLength, spellcheck: false }); }
  function field(label, child) { return add(el("label"), el("span", label), child); }
  function button(label, action) { return Object.assign(el("button", label), { type: "button", onclick: action }); }
  let active;

  async function open(sid, api) {
    if (active?.open) return;
    const lang = document.documentElement.lang;
    const pt = lang.toLowerCase().startsWith("pt");
    const t = key => labels[key][pt ? 1 : 0];
    const call = (action, payload = {}) => api("/api/sessions/" + encodeURIComponent(sid) + "/extensions",
      { action, lang, ...payload });
    const dialog = active = el("dialog");
    dialog.className = "fh-extensions";
    dialog.setAttribute("data-i18n-ignore", "");
    const title = el("h2", t("title"));
    title.id = "fh-extensions-title";
    dialog.setAttribute("aria-labelledby", title.id);
    const status = el("p");
    status.setAttribute("role", "status");
    const panel = el("div");
    let pending = false;
    const run = async job => {
      if (pending) return;
      pending = panel.inert = true;
      status.textContent = t("busy");
      delete status.dataset.error;
      try { status.textContent = await job() || ""; }
      catch (error) {
        status.dataset.error = "true";
        status.textContent = error?.message || t("failed");
      } finally { pending = panel.inert = false; }
    };
    const skillList = el("select");
    const editor = el("fieldset");
    const alias = input(40);
    const markdown = Object.assign(el("textarea"), { rows: 12, spellcheck: false, maxLength: 196608 });
    const auto = Object.assign(el("input"), { type: "checkbox" });
    const origin = el("p");
    const editorImpact = el("div");
    const editorActions = el("div");
    let revision = "", baseline = "", editKey = "", comesFrom;
    const draft = () => ({ alias: alias.value.trim(), content: markdown.value, discoverable: auto.checked, revision });
    const dirty = () => JSON.stringify(draft()) !== baseline;
    const canLeave = () => !pending && (!dirty() || window.confirm(t("discard")));
    const close = () => { if (canLeave()) dialog.close(); };
    const keepDraft = event => { if (dirty()) { event.preventDefault(); event.returnValue = ""; } };
    dialog.addEventListener("cancel", event => { if (!canLeave()) event.preventDefault(); });
    dialog.addEventListener("close", () => {
      window.removeEventListener("beforeunload", keepDraft);
      dialog.remove();
      if (active === dialog) active = null;
    }, { once: true });
    window.addEventListener("beforeunload", keepDraft);

    function impact(result) {
      const n = value => value.toLocaleString(pt ? "pt-BR" : "en");
      const estimate = el("dl");
      for (const [key, count] of [["fileTokens", "file_tokens"], ["contextTokens", "context_tokens"]]) {
        const before = result.before[count], after = result.after[count];
        add(estimate, el("dt", t(key)), el("dd", before === after ? n(after) : n(before) + " → " + n(after)));
      }
      if (result.context_window) add(estimate, el("dt", t("window")), el("dd", n(result.context_window)));
      return add(el("div"), el("strong", t("tokens")), estimate, el("small", t("estimate")));
    }

    const save = button(t("save"), () => run(async () => {
      const result = await call("save", { ...draft(), preview: editKey });
      setDraft(result);
      await refresh(result.alias);
      return t("saved");
    }));
    function resetEditPreview() {
      editKey = "";
      save.disabled = true;
      editorImpact.replaceChildren();
    }
    const sample = name =>
      ["---", "name: " + name, "description: " + t("description"), "---", "", t("instructions"), ""].join("\n");
    function setDraft(result) {
      alias.value = result?.alias || "my-skill";
      alias.readOnly = !!result;
      markdown.value = result?.content ?? sample(alias.value);
      revision = result?.revision || "";
      auto.checked = result?.impact?.after?.discoverable ?? result?.impact?.discoverable ?? false;
      comesFrom = result?.origin ?? (result ? comesFrom : null);
      origin.hidden = !comesFrom;
      origin.textContent = comesFrom ? t("origin") + ": " + comesFrom.plugin + " / " + comesFrom.skill : "";
      baseline = JSON.stringify(draft());
      resetEditPreview();
    }
    setDraft();
    alias.oninput = () => {
      const previousSampleName = markdown.value.split("\n")[1]?.slice(6);
      if (markdown.value === sample(previousSampleName)) markdown.value = sample(alias.value.trim());
      resetEditPreview();
    };
    markdown.oninput = auto.onchange = resetEditPreview;
    async function refresh(selected = revision ? alias.value : "") {
      const data = await call("list");
      skillList.replaceChildren(option(t("choose"), ""), ...data.skills.map(row =>
        option("/" + row.name + (row.description ? " · " + row.description : ""), row.alias)));
      skillList.value = selected;
    }
    skillList.onchange = () => {
      const selected = skillList.value;
      skillList.value = revision ? alias.value : "";
      if (!selected || !canLeave()) return;
      run(async () => {
        const result = await call("read", { alias: selected });
        comesFrom = result.origin;
        setDraft(result);
        skillList.value = selected;
      });
    };
    const newSkill = button(t("new"), () => {
      if (!canLeave()) return;
      skillList.value = "";
      setDraft();
      alias.focus();
    });
    editorActions.className = "fh-extensions-actions";
    add(editorActions, button(t("preview"), () => run(async () => {
      resetEditPreview();
      const result = await call("preview", draft());
      editKey = result.preview;
      editorImpact.append(impact(result.impact));
      save.disabled = false;
      return t("reviewed");
    })), save);
    add(editor, el("legend", t("private")), field(t("choose"), skillList),
      add(Object.assign(el("div"), { className: "fh-extensions-actions" }), newSkill,
        button(t("reload"), () => run(() => refresh()))),
      field(t("name"), alias), origin, field("SKILL.md", markdown), field(t("auto"), auto),
      editorImpact, editorActions);

    const importer = el("fieldset");
    const source = input(2000);
    const catalog = el("select");
    const wizard = el("div");
    const pluginName = el("p");
    const mode = add(el("select"), option(t("installMode"), "install"), option(t("syncMode"), "sync"));
    const destination = input(40);
    const importPreview = el("div");
    let batch, reviewed;
    const viewed = new Map(), selected = new Map();
    const importData = () => ({ mode: mode.value, alias: destination.value.trim(),
      source: source.value.trim(), skill: catalog.value });
    const apply = button(t("install"), () => run(async () => {
      if (!reviewed) return;
      const { payload, result: preview } = reviewed;
      resetImportPreview();
      const result = await call(payload.mode, { ...payload, preview: preview.preview });
      await refresh();
      if (!result.changed) return t("unchanged");
      return t(payload.mode === "sync" ? "synced" : "imported") + " /" + result.alias + "."
        + (result.recovery ? " " + t("backup") + " " + result.recovery : "");
    }));
    function invalidateReview() {
      reviewed = undefined;
      apply.hidden = true;
    }
    function resetImportPreview() {
      invalidateReview();
      viewed.clear();
      selected.clear();
      apply.textContent = t(mode.value === "sync" ? "sync" : "install");
      importPreview.replaceChildren();
    }
    function suggest() {
      const selection = batch?.skills.find(row => row.id === catalog.value);
      if (selection) destination.value = mode.value === "sync" && comesFrom?.skill === selection.id
        && comesFrom?.plugin === batch.plugin ? alias.value : selection.alias;
      resetImportPreview();
    }
    source.oninput = () => {
      wizard.hidden = true;
      batch = undefined;
      pluginName.textContent = "";
      resetImportPreview();
    };
    catalog.onchange = mode.onchange = suggest;
    destination.oninput = resetImportPreview;
    wizard.hidden = true;
    function attachment(row, payload) {
      const item = add(el("li"), el("strong", row.path));
      const outcome = row.bytes == null ? "absentAsset"
        : ({ add: "addAsset", update: "updateAsset", keep: "keepAsset" }[row.change] || "omittedAsset");
      const disposition = el("p", t(outcome));
      add(item, disposition);
      if (row.bytes == null) return item;
      const file = viewed.get(row.path);
      const preview = el("pre", file?.content);
      preview.hidden = !file;
      preview.tabIndex = 0;
      const include = Object.assign(el("input"), { type: "checkbox", disabled: !file, checked: row.selected });
      include.setAttribute("aria-label", t("include") + ": " + row.path);
      include.onchange = () => {
        if (include.checked) selected.set(row.path, viewed.get(row.path).sha256);
        else selected.delete(row.path);
        invalidateReview();
        disposition.hidden = true;
        status.textContent = t("reviewAgain");
      };
      const view = button(t("view"), () => run(async () => {
        const next = await call("preview_asset", { source: payload.source, skill: payload.skill, path: row.path });
        viewed.set(row.path, next);
        if (include.checked && selected.get(row.path) !== next.sha256) {
          include.checked = false;
          include.onchange();
        }
        preview.textContent = next.content;
        preview.hidden = include.disabled = false;
        return reviewed ? "" : t("reviewAgain");
      }));
      view.setAttribute("aria-label", t("view") + ": " + row.path);
      return add(item, view, field(t("include"), include), preview);
    }
    add(wizard, field(t("selectSource"), catalog), field(t("action"), mode), field(t("target"), destination),
      importPreview, add(Object.assign(el("div"), { className: "fh-extensions-actions" }),
        button(t("reviewImport"), () => run(async () => {
          invalidateReview();
          const payload = { ...importData(), attachments: Object.fromEntries(selected) };
          let result;
          try { result = await call("preview_import", payload); }
          catch (error) { resetImportPreview(); throw error; }
          reviewed = { payload, result };
          pluginName.textContent = result.plugin;
          const content = add(el("details"), el("summary", t("markdown")), el("pre", result.content));
          content.open = true;
          const assets = add(el("div"), el("strong", t("assets")), result.assets.length
            ? add(el("ul"), ...result.assets.map(row => attachment(row, payload))) : el("p", t("none")));
          assets.className = "fh-extension-assets";
          importPreview.replaceChildren(impact(result.impact), content, assets);
          if (!result.changed) return t("unchanged");
          apply.hidden = false;
          return t("reviewed");
        })), apply));
    resetImportPreview();
    add(importer, el("legend", t("sourceSection")), el("p", t("sourceHint")), field(t("sourceLabel"), source),
      button(t("scan"), () => run(async () => {
        wizard.hidden = true;
        resetImportPreview();
        pluginName.textContent = "";
        batch = await call("inspect", { source: source.value.trim() });
        catalog.replaceChildren(...batch.skills.map(row => option(row.id, row.id)));
        pluginName.textContent = batch.plugin;
        if (!batch.skills.length) return t("empty");
        wizard.hidden = false;
        suggest();
      })), pluginName, wizard);
    add(panel, editor, importer);
    add(dialog, add(el("header"), title, button(t("close"), close)), el("p", t("intro")), status, panel);
    document.body.append(dialog);
    dialog.showModal();
    await run(() => refresh());
  }

  window.FreehandExtensions = { open };
})();
