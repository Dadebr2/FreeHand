(() => {
  "use strict";

  const labels = {
    title: ["Swarm 2.0", "Swarm 2.0"], kicker: ["TEAMS", "EQUIPES"], close: ["Close", "Fechar"],
    intro: ["Run a team in the background and follow its work here.",
      "Execute uma equipe em segundo plano e acompanhe o trabalho aqui."],
    activity: ["Activity", "Acompanhamento"], builder: ["Team builder", "Montar equipe"],
    newJob: ["New team run", "Nova execução"], history: ["Run history", "Histórico de execuções"],
    latest: ["Follow latest run", "Acompanhar a mais recente"],
    noJob: ["No run to show yet.", "Nenhuma execução para exibir."],
    goal: ["Goal", "Objetivo"], defaultTeam: ["Quick setup", "Configuração rápida"],
    profile: ["Team profile", "Perfil da equipe"],
    workers: ["Workers", "Integrantes"], review: ["Independent review", "Revisão independente"],
    tools: ["Allow workspace tools", "Permitir ferramentas no workspace"],
    worktree: ["Use one Git worktree per worker", "Usar uma worktree Git por integrante"],
    worktreeHint: ["Worktrees start from the committed source and remain for inspection.",
      "As worktrees partem do código commitado e ficam disponíveis para inspeção."],
    trustHint: ["Workspace tools are unavailable for this session.",
      "As ferramentas do workspace estão indisponíveis nesta sessão."],
    start: ["Start team", "Iniciar equipe"], savedProfile: ["Saved profiles", "Perfis salvos"],
    choose: ["Select a profile", "Selecione um perfil"], load: ["Load profile", "Carregar perfil"],
    delete: ["Delete profile", "Excluir perfil"], confirmDelete: ["Confirm deletion", "Confirmar exclusão"],
    keep: ["Go back", "Voltar"], newDraft: ["New draft", "Novo rascunho"],
    profileName: ["Profile name", "Nome do perfil"],
    profileHint: ["Use 1–64 letters (A–Z), digits, dots, underscores or hyphens. Start with a letter or digit.",
      "Use de 1 a 64 letras (A–Z), números, pontos, sublinhados ou hífens. Comece com letra ou número."],
    loadHint: ["Loading a profile or opening a new draft replaces the current draft.",
      "Carregar um perfil ou abrir um novo rascunho substitui o rascunho atual."],
    role: ["Role", "Função"], roleId: ["Role ID", "ID da função"], reviewer: ["Reviewer", "Revisor"],
    addRole: ["Add role", "Adicionar função"], remove: ["Remove", "Remover"],
    instructions: ["Role instructions", "Instruções da função"], model: ["Model", "Modelo"],
    sessionModel: ["Session model", "Modelo da sessão"], effort: ["Effort", "Esforço"],
    defaultEffort: ["Default effort", "Esforço padrão"], skills: ["Named skills", "Skills por nome"],
    chooseSkill: ["Select a skill to add", "Selecione uma skill para adicionar"],
    addSkill: ["Add skill", "Adicionar skill"],
    unavailable: ["Unavailable", "Indisponível"], refresh: ["Refresh catalog", "Atualizar catálogo"],
    catalogHint: ["Choose explicit skills from the session catalog (up to 4 per role).",
      "Escolha as skills pelo catálogo da sessão (até 4 por função)."],
    catalogError: ["Could not load the catalog.", "Não foi possível carregar o catálogo."],
    duplicate: ["Each worker and reviewer needs a different role ID.",
      "Use IDs diferentes para cada integrante e revisor."],
    save: ["Save profile", "Salvar perfil"], saved: ["Profile saved.", "Perfil salvo."],
    deleted: ["Profile deleted.", "Perfil excluído."],
    loading: ["Loading…", "Carregando…"],
    failed: ["Could not update Swarm.", "Não foi possível atualizar a execução da equipe."],
    stale: ["Live update failed. Data may be out of date.",
      "A atualização falhou. Os dados podem estar desatualizados."],
    sending: ["Sending…", "Enviando…"], updated: ["Request processed.", "Solicitação processada."],
    target: ["Control target", "Alvo dos comandos"], whole: ["Whole team", "Equipe inteira"],
    resumeWorker: ["Select a paused or interrupted worker to resume it.",
      "Selecione um integrante pausado ou interrompido para retomar seu trabalho."],
    pause: ["Pause", "Pausar"], cancel: ["Cancel run or worker", "Cancelar execução ou integrante"],
    confirmCancel: ["Confirm cancellation", "Confirmar cancelamento"], resume: ["Resume", "Retomar"],
    relay: ["Share report", "Compartilhar relatório"],
    source: ["Report source (first 2,000 characters)", "Origem do relatório (primeiros 2.000 caracteres)"],
    message: ["Message", "Mensagem"], redirect: ["Redirect", "Redirecionar"],
    messageText: ["Message to unfinished workers", "Mensagem aos integrantes com trabalho pendente"],
    redirectText: ["Replacement task", "Nova tarefa"], send: ["Send", "Enviar"],
    messageHint: ["Workers receive notes on a later model request.",
      "Os integrantes recebem as mensagens em uma próxima chamada ao modelo."],
    ack: ["I inspected the affected workspace(s) and understand the interrupted work will restart.",
      "Inspecionei os workspaces afetados e entendo que o trabalho interrompido será reiniciado."],
    task: ["Task", "Tarefa"], unassigned: ["Awaiting assignment", "Aguardando distribuição"],
    elapsed: ["Attempt time", "Tempo em tentativas"], wall: ["Wall time", "Tempo decorrido"],
    observed: ["Live time since shown", "Tempo ativo observado"], input: ["Input tokens", "Tokens de entrada"],
    output: ["Output tokens", "Tokens de saída"], cost: ["Cost (USD)", "Custo (USD)"],
    partialUsage: ["Usage may be incomplete", "O consumo pode estar incompleto"],
    requests: ["Requests", "Chamadas"], unknown: ["Unknown", "Desconhecido"],
    requesting: ["Model request in progress", "Chamada ao modelo em andamento"],
    pendingPath: ["Path reserved", "Caminho reservado"],
    report: ["Worker report", "Relato do integrante"], final: ["Final answer", "Resposta final"],
    noneYet: ["No answer available.", "Ainda não há resposta."],
    messages: ["Operator messages", "Mensagens do operador"],
    queued: ["Queued", "Na fila"], running: ["Running", "Em andamento"], planning: ["Planning", "Planejando"],
    reviewing: ["Reviewing", "Em revisão"], synthesizing: ["Writing final answer", "Redigindo resposta final"],
    paused: ["Paused", "Pausado"], pausing: ["Pausing", "Pausando"], interrupted: ["Interrupted", "Interrompido"],
    stopping: ["Stopping", "Parando"], cancelled: ["Cancelled", "Cancelado"], cancelling: ["Cancelling", "Cancelando"],
    completed: ["Completed", "Concluído"], partial: ["Partial result", "Resultado parcial"],
    timed_out: ["Timed out", "Tempo limite excedido"], failedState: ["Failed", "Falhou"],
  };
  const FINISHED = new Set(["completed", "partial", "failed", "cancelled", "timed_out"]);
  const RESUMABLE = ["interrupted", "paused"];
  const ID = /^[a-zA-Z0-9][a-zA-Z0-9_.-]{0,63}$/;
  const POLL_MS = 2000;
  let active;

  function el(tag, text, className) {
    const node = document.createElement(tag);
    if (text != null) node.textContent = text;
    if (className) node.className = className;
    return node;
  }
  function add(node, ...children) { node.append(...children); return node; }
  function div(className, ...children) { return add(el("div", null, className), ...children); }
  function button(text, onclick, className) {
    return Object.assign(el("button", text, className), { type: "button", onclick });
  }
  function input(maxLength) {
    return Object.assign(el("input"), { type: "text", maxLength, spellcheck: false });
  }
  function textarea(maxLength, rows) { return Object.assign(el("textarea"), { maxLength, rows }); }
  function checkbox() { return Object.assign(el("input"), { type: "checkbox" }); }
  function field(text, node, className = "fh-team-field") {
    return add(el("label", null, className), el("span", text), node); }
  function check(text, node) { return add(el("label", null, "fh-team-check"), node, el("span", text));
  }
  function fold(title, ...children) {
    return add(el("details", null, "fh-team-fold"), el("summary", title), ...children);
  }
  function announce(role) {
    const node = el("div", null, "fh-team-notice");
    node.setAttribute("role", role);
    return node;
  }
  function say(node, value) { if (node.textContent !== value) node.textContent = value; }
  function choices(select, entries, value) {
    const signature = JSON.stringify(entries);
    if (select.dataset.options !== signature) {
      select.replaceChildren(...entries.map(([id, label]) => Object.assign(el("option", label), { value: id })));
      select.dataset.options = signature;
    }
    if (select.value !== value) select.value = value;
  }

  function close() { active?.dispose(); }

  function open(sid, api) {
    if (typeof sid !== "string" || !sid || typeof api !== "function") return;
    if (active?.sid === sid && active.dialog.open) {
      active.dialog.querySelector("h2").focus();
      return;
    }
    close();
    const pt = document.documentElement.lang.toLowerCase().startsWith("pt");
    const locale = pt ? "pt-BR" : "en-US";
    const t = key => labels[key][pt ? 1 : 0];
    const stateText = state => state === "failed" ? t("failedState") :
      (Object.hasOwn(labels, state) ? t(state) : state);
    const qty = new Intl.NumberFormat(locale);
    const dollars = new Intl.NumberFormat(locale, { minimumFractionDigits: 2, maximumFractionDigits: 6 });
    const clock = new Intl.DateTimeFormat(locale, { dateStyle: "short", timeStyle: "short" });
    const duration = seconds => {
      const n = Math.max(0, Math.floor(seconds));
      return n < 60 ? n + " s" : n < 3600 ? Math.floor(n / 60) + " min " + n % 60 + " s" :
        Math.floor(n / 3600) + " h " + Math.floor(n / 60) % 60 + " min";
    };
    const call = body => api("/api/sessions/" + encodeURIComponent(sid) + "/teams", body);
    const opener = document.activeElement;
    const dialog = el("dialog", null, "fh-teams");
    dialog.setAttribute("data-i18n-ignore", "");
    dialog.setAttribute("aria-labelledby", "fh-teams-title");
    const title = Object.assign(el("h2", t("title")), { id: "fh-teams-title", tabIndex: -1 });
    let disposed = false, timer, version = 0, reading = false, pending = false, catalogBusy = false;
    let selected = "", state, jobView, stale = false, catalog = { models: [], skills: [] }, refreshNow = false;
    const panel = { sid, dialog, dispose };
    active = panel;
    const alive = () => !disposed && active === panel && dialog.open;
    function dispose() {
      if (disposed) return;
      disposed = true;
      clearTimeout(timer);
      window.removeEventListener("pagehide", dispose);
      window.removeEventListener("popstate", dispose);
      window.removeEventListener("hashchange", dispose);
      if (dialog.open) dialog.close();
      dialog.remove();
      if (active === panel) {
        active = null;
        if (opener?.isConnected && document.activeElement === document.body) opener.focus();
      }
    }
    dialog.addEventListener("close", dispose);
    dialog.addEventListener("keydown", event => event.stopPropagation());
    window.addEventListener("pagehide", dispose);
    window.addEventListener("popstate", dispose);
    window.addEventListener("hashchange", dispose);

    const live = el("section", null, "fh-team-live");
    const builder = el("section", null, "fh-team-builder");
    const activity = button(t("activity"), () => show(false));
    const build = button(t("builder"), () => { show(true); if (!catalogLoaded) loadCatalog(); });
    function show(editing) {
      live.hidden = editing;
      builder.hidden = !editing;
      activity.setAttribute("aria-pressed", String(!editing));
      build.setAttribute("aria-pressed", String(editing));
    }
    const loading = announce("status"), actionStatus = announce("status"), actionError = announce("alert");
    const jobList = el("select"), jobMount = el("div");
    jobList.onchange = () => {
      selected = jobList.value;
      version++;
      renderJob(null, t("loading"));
      pollSoon(0);
    };
    const goal = textarea(24000, 3), profileSelect = el("select"), workerCount = el("select");
    goal.required = true;
    choices(workerCount, [1, 2, 3, 4].map(n => [String(n), qty.format(n)]), "3");
    const review = checkbox(), tools = checkbox(), worktree = checkbox();
    const startButton = Object.assign(el("button", t("start"), "fh-team-primary"), { type: "submit" });
    const quick = div("fh-team-row", field(t("workers"), workerCount), check(t("review"), review));
    const trustHint = el("p", t("trustHint"));
    const worktreeHint = el("p", t("worktreeHint"));
    const form = el("form"), configuration = el("fieldset");
    const startFold = fold(t("newJob"), add(form, add(configuration, field(t("goal"), goal),
      field(t("profile"), profileSelect), quick, check(t("tools"), tools), trustHint,
      check(t("worktree"), worktree), worktreeHint, div("fh-team-actions", startButton))));
    profileSelect.onchange = tools.onchange = worktree.onchange = () => syncStart();
    form.onsubmit = event => {
      event.preventDefault();
      if (!goal.value.trim() || configuration.disabled || startButton.disabled) return;
      const profile = profileSelect.value;
      const body = { action: "start", goal: goal.value.trim(), workers: Number(workerCount.value),
        review: !profile && !!review.checked, tools: !!tools.checked, worktree: !!worktree.checked };
      if (profile) body.profile = profile;
      mutate(body, () => {
        goal.value = "";
        tools.checked = worktree.checked = false;
        startFold.open = false;
      });
    };
    function syncStart() {
      const named = profileSelect.value;
      quick.hidden = !!named;
      configuration.disabled = pending || stale || !state;
      tools.disabled = state?.trusted !== true;
      if (tools.disabled) tools.checked = false;
      worktree.disabled = !tools.checked;
      if (worktree.disabled) worktree.checked = false;
      trustHint.hidden = !tools.disabled;
      worktreeHint.hidden = !worktree.checked;
      startButton.disabled = !!named && !Object.hasOwn(state?.profiles || {}, named);
    }
    add(live, startFold, field(t("history"), jobList), jobMount);

    const profileList = el("select"), name = input(64), savedList = el("fieldset"), editor = el("fieldset");
    name.required = true;
    name.pattern = "[a-zA-Z0-9][a-zA-Z0-9_.\-]{0,63}";
    const catalogInfo = announce("status");
    let catalogLoaded = false;
    const refresh = button(t("refresh"), loadCatalog);
    const members = div("fh-team-members"), reviewerMount = el("div"), includeReviewer = checkbox();
    let roles = [], reviewerRole;
    const addRole = button(t("addRole"), () => {
      let n = 1;
      const ids = [reviewerRole, ...roles].map(role => role.read().id.toLowerCase());
      while (ids.includes("worker-" + n)) n++;
      appendRole({ id: "worker-" + n }).focus();
    });
    includeReviewer.onchange = () => {
      reviewerRole.node.disabled = reviewerMount.hidden = !includeReviewer.checked;
    };
    const load = button(t("load"), () => loadProfile(profileList.value, state.profiles[profileList.value]));
    const askDelete = button(t("delete"), () => {
      deleteActions.hidden = false;
      confirmDelete.focus();
    }, "fh-team-danger");
    const confirmDelete = button(t("confirmDelete"), () => {
      const current = profileList.value;
      mutate({ action: "delete", name: current }, () => { deleteActions.hidden = true; }, "deleted");
    }, "fh-team-danger");
    const undoDelete = button(t("keep"), () => { deleteActions.hidden = true; askDelete.focus(); });
    const deleteActions = div("fh-team-actions", confirmDelete, undoDelete);
    deleteActions.hidden = true;
    profileList.onchange = () => { deleteActions.hidden = true; syncProfiles(); };
    const profileForm = el("form");
    const save = Object.assign(el("button", t("save"), "fh-team-primary"), { type: "submit" });
    profileForm.onsubmit = event => {
      event.preventDefault();
      const profile = { roles: roles.map(role => role.read()),
        reviewer: includeReviewer.checked ? reviewerRole.read() : null };
      const ids = [...profile.roles, ...(profile.reviewer ? [profile.reviewer] : [])]
        .map(role => role.id.toLowerCase());
      if (new Set(ids).size !== ids.length) {
        say(actionError, t("duplicate"));
        return;
      }
      const key = name.value.trim();
      if (!ID.test(key) || !ids.every(id => ID.test(id))) return;
      mutate({ action: "save", name: key, profile }, null, "saved");
    };
    add(builder, add(savedList, field(t("savedProfile"), profileList), div("fh-team-actions", load, askDelete,
      button(t("newDraft"), () => { loadProfile(""); name.focus(); })), deleteActions, el("p", t("loadHint"))),
    div("fh-team-catalog", refresh, catalogInfo, el("p", t("catalogHint"))),
    add(profileForm, add(editor, field(t("profileName"), name), el("p", t("profileHint")), members, addRole,
      check(t("review"), includeReviewer), reviewerMount, div("fh-team-actions", save))));

    function appendRole(spec) {
      const role = roleEditor(spec, false);
      roles.push(role);
      members.append(role.node);
      syncRoles();
      return role.id;
    }
    function syncRoles() {
      roles.forEach((role, i) => role.sync(i + 1, roles.length === 1));
      reviewerRole?.sync();
      addRole.disabled = roles.length >= 4;
    }
    function loadProfile(key, profile) {
      name.value = key;
      members.replaceChildren();
      roles = [];
      const spec = profile?.reviewer;
      includeReviewer.checked = !!spec;
      reviewerRole = roleEditor(spec || { id: "review" }, true);
      reviewerMount.replaceChildren(reviewerRole.node);
      reviewerRole.node.disabled = !spec;
      reviewerMount.hidden = !spec;
      for (const role of profile?.roles || [{ id: "worker-1" }]) appendRole(role);
    }
    function roleEditor(spec, isReviewer) {
      const legend = el("legend"), id = input(64), instructions = textarea(4000, 3);
      const model = el("select"), effort = el("select"), skillList = el("select"), chips = div("fh-team-chips");
      const skills = [...(spec.skills || [])];
      id.required = true;
      id.pattern = name.pattern;
      id.value = spec.id;
      instructions.value = spec.instructions || "";
      const unavailable = value => value + " · " + t("unavailable");
      function syncCatalog(modelId = model.value, effortId = effort.value) {
        const models = catalog.models.map(item => [item.id, item.id]);
        const efforts = (catalog.models.find(item => item.id === modelId)?.efforts || []).map(value => [value, value]);
        if (modelId && !models.some(([key]) => key === modelId)) models.push([modelId, unavailable(modelId)]);
        if (effortId && !efforts.some(([key]) => key === effortId)) efforts.push([effortId, unavailable(effortId)]);
        choices(model, [["", t("sessionModel")], ...models], modelId);
        choices(effort, [["", t("defaultEffort")], ...efforts], effortId);
        drawSkills();
      }
      model.onchange = () => syncCatalog(model.value, "");
      const addSkill = button(t("addSkill"), () => {
        if (addSkill.disabled) return;
        skills.push(skillList.value);
        drawSkills();
        (addSkill.disabled ? chips.firstElementChild : skillList)?.focus();
      });
      skillList.onchange = () => { addSkill.disabled = !skillList.value || skills.length >= 4; };
      function drawSkills() {
        const available = catalog.skills.filter(skill => !skills.includes(skill));
        choices(skillList, [["", t("chooseSkill")], ...available.map(skill => [skill, skill])],
          available.includes(skillList.value) ? skillList.value : "");
        skillList.disabled = !available.length || skills.length >= 4;
        skillList.onchange();
        chips.replaceChildren(...skills.map((skill, i) => {
          const tag = button(skill + " ×", () => { skills.splice(i, 1); drawSkills(); skillList.focus(); });
          tag.setAttribute("aria-label", t("remove") + ": " + skill);
          if (catalogLoaded && !catalog.skills.includes(skill)) tag.textContent = unavailable(skill) + " ×";
          return tag;
        }));
      }
      const remove = button(t("remove"), () => {
        const i = roles.findIndex(role => role.node === node);
        if (roles.length === 1 || i < 0) return;
        roles.splice(i, 1);
        node.remove();
        syncRoles();
        roles[Math.min(i, roles.length - 1)].id.focus();
      });
      remove.hidden = isReviewer;
      const node = add(el("fieldset", null, "fh-team-role"), legend,
        div("fh-team-row", field(t("roleId"), id), field(t("model"), model), field(t("effort"), effort)),
        field(t("instructions"), instructions),
        div("fh-team-row", field(t("skills"), skillList), addSkill), chips, remove);
      syncCatalog(spec.model || "", spec.effort || "");
      return { node, id, syncCatalog,
        sync: (n, last) => {
          say(legend, isReviewer ? t("reviewer") : t("role") + " " + n);
          remove.disabled = last;
        },
        read: () => ({ id: id.value.trim(), instructions: instructions.value.trim(), model: model.value || null,
          effort: effort.value || null, skills: [...skills] }),
      };
    }
    async function loadCatalog() {
      if (!alive() || catalogBusy) return;
      refresh.disabled = catalogBusy = true;
      say(catalogInfo, t("loading"));
      try {
        const result = await call({ action: "catalog" });
        if (!alive()) return;
        if (!Array.isArray(result?.models) || !Array.isArray(result.skills)) throw new Error(t("failed"));
        catalog = result;
        catalogLoaded = true;
        for (const role of [...roles, reviewerRole]) role.syncCatalog();
        say(catalogInfo, "");
      } catch (error) {
        if (alive()) say(catalogInfo, t("catalogError") + (error?.message ? " " + error.message : ""));
      } finally {
        refresh.disabled = catalogBusy = false;
      }
    }

    function syncProfiles() {
      const entries = Object.keys(state?.profiles || {}).sort((a, b) => a.localeCompare(b, locale))
        .map(key => [key, key]);
      const has = value => entries.some(([key]) => key === value);
      choices(profileSelect, [["", t("defaultTeam")], ...entries], has(profileSelect.value) ? profileSelect.value : "");
      choices(profileList, [["", t("choose")], ...entries], has(profileList.value) ? profileList.value : "");
      load.disabled = askDelete.disabled = !profileList.value;
      if (!profileList.value) deleteActions.hidden = true;
      savedList.disabled = editor.disabled = pending || !state;
    }
    function apply(snapshot) {
      if (!snapshot || !Array.isArray(snapshot.jobs) || !snapshot.profiles) throw new Error(t("failed"));
      const initial = !state;
      state = snapshot;
      const entries = snapshot.jobs.map(summary => {
        const goalName = summary.goal.replace(/\s+/g, " ");
        return [summary.id, [clock.format(summary.created_at * 1000), stateText(summary.state),
          goalName.length > 90 ? goalName.slice(0, 89) + "…" : goalName].join(" · ")];
      });
      if (selected && !entries.some(([id]) => id === selected)) entries.push([selected, selected]);
      choices(jobList, [["", t("latest")], ...entries], selected);
      syncProfiles();
      syncStart();
      renderJob(snapshot.job, t("noJob"));
      if (initial && !snapshot.job) startFold.open = true;
    }
    function pollSoon(delay = POLL_MS) {
      clearTimeout(timer);
      if (!alive() || pending) return;
      if (reading) {
        if (delay === 0) refreshNow = true;
        return;
      }
      if (delay === 0) void poll();
      else timer = setTimeout(poll, delay);
    }
    async function poll() {
      if (!alive() || pending || reading) return;
      reading = true;
      const request = version;
      try {
        const snapshot = await call(selected ? { action: "state", id: selected } : { action: "state" });
        if (alive() && request === version) {
          stale = false;
          apply(snapshot);
          say(loading, "");
        }
      } catch (error) {
        if (alive() && request === version) {
          stale = true;
          syncStart();
          jobView?.controls();
          say(loading, (state ? t("stale") : t("failed")) + (error?.message ? " " + error.message : ""));
        }
      } finally {
        reading = false;
        const delay = refreshNow ? 0 : POLL_MS;
        refreshNow = false;
        pollSoon(delay);
      }
    }
    async function mutate(body, done, success = "updated") {
      if (!alive() || pending) return;
      clearTimeout(timer);
      version++;
      pending = true;
      jobList.disabled = true;
      syncStart();
      syncProfiles();
      jobView?.controls();
      say(actionError, "");
      say(actionStatus, t("sending"));
      try {
        const snapshot = await call(body);
        if (!alive()) return;
        if (body.action === "start" && !snapshot?.job) throw new Error(t("failed"));
        if (body.action === "start") selected = snapshot.job.id;
        // Profile mutations have no job ID; their snapshot can point to the latest run.
        if (selected && ["save", "delete"].includes(body.action) && snapshot?.job?.id !== selected) {
          apply({ ...snapshot, job: jobView?.snapshot() || null });
          refreshNow = true;
        } else {
          stale = false;
          apply(snapshot);
        }
        done?.();
        if (body.action === "save") { profileList.value = body.name; syncProfiles(); }
        say(actionStatus, t(success));
        say(loading, "");
      } catch (error) {
        if (alive()) {
          say(actionStatus, "");
          say(actionError, error?.message || t("failed"));
          refreshNow = true;
        }
      } finally {
        pending = false;
        if (alive()) {
          jobList.disabled = false;
          syncStart();
          syncProfiles();
          jobView?.controls();
          const delay = refreshNow ? 0 : POLL_MS;
          if (!reading) refreshNow = false;
          pollSoon(delay);
        }
      }
    }

    function renderJob(job, fallback) {
      if (!job) {
        if (jobView || !jobMount.firstElementChild) jobMount.replaceChildren(el("p", fallback, "fh-team-empty"));
        else say(jobMount.firstElementChild, fallback);
        jobView = null;
        return;
      }
      if (jobView?.id !== job.id) {
        jobView = makeJob(job.id);
        jobMount.replaceChildren(jobView.node);
      }
      jobView.update(job);
    }
    function metrics(node, stats, extra = []) {
      const s = stats || {};
      const format = (value, fn) => Number.isFinite(value) ? fn(value) : "—";
      const cost = s.cost_known === false ?
        t("unknown") + (s.cost_usd > 0 ? " (≥ " + dollars.format(s.cost_usd) + ")" : "") :
        format(s.cost_usd, value => dollars.format(value));
      const pairs = [...extra, [t("elapsed"), format(s.elapsed_s, duration)],
        [t("input"), format(s.input_tokens, value => qty.format(value))],
        [t("output"), format(s.output_tokens, value => qty.format(value))],
        [t("cost"), cost], [t("requests"), format(s.requests, value => qty.format(value))]];
      const key = JSON.stringify([pairs, s.usage_complete]);
      if (node.dataset.render === key) return;
      node.dataset.render = key;
      node.replaceChildren(...pairs.map(([label, value]) => div("fh-team-stat", el("dt", label), el("dd", value))));
      if (s.usage_complete === false) node.append(div("fh-team-stat", el("dt", t("partialUsage")), el("dd", "—")));
    }
    function badge(node, value) {
      say(node, stateText(value));
      node.dataset.state = value;
    }
    function unitCard(heading, isReview = false) {
      const status = el("span", null, "fh-team-badge"), model = el("code"), effort = el("code");
      const query = el("p", t("requesting")), task = el("p", null, "fh-team-task"), path = el("code");
      const pathLine = div("fh-team-path", el("span", "Git worktree"), path, el("small", t("pendingPath")));
      const figures = el("dl", null, "fh-team-metrics"), error = el("p", null, "fh-team-problem");
      const report = el("pre", null, "fh-team-text"), reportFold = fold(t("report"), report);
      const detail = div("fh-team-unit-body", div("fh-team-spec", div("fh-team-field", el("span", t("model")), model),
        div("fh-team-field", el("span", t("effort")), effort)), task, query, figures, pathLine, error);
      const caption = el(isReview ? "strong" : "h4", heading);
      const head = add(el(isReview ? "span" : "div", null, "fh-team-unit-head"), caption, status);
      const card = isReview ? add(el("details", null, "fh-team-fold"), add(el("summary"), head), detail, report) :
        add(el("article", null, "fh-team-worker"), head, detail, reportFold);
      let observation;
      return { node: card, update(unit) {
        const available = !!unit;
        card.hidden = !available;
        if (!available) return;
        badge(status, unit.state);
        if (isReview) say(caption, heading + " · " + unit.id);
        say(model, unit.model || t("sessionModel"));
        say(effort, unit.effort || t("defaultEffort"));
        task.hidden = isReview;
        say(task, unit.task ? t("task") + ": " + unit.task : t("unassigned"));
        query.hidden = !unit.in_request;
        pathLine.hidden = !unit.worktree;
        pathLine.lastElementChild.hidden = !!unit.worktree_ready;
        say(path, unit.worktree || "");
        error.hidden = !unit.error;
        say(error, unit.error || "");
        reportFold.hidden = !unit.result;
        say(report, unit.result || t("noneYet"));
        const running = unit.state === "running";
        const attempt = unit.stats?.attempts;
        if (!running) observation = null;
        else if (!observation || observation.attempt !== attempt) observation = { attempt, at: Date.now() };
        const extra = observation ? [[t("observed"), duration((Date.now() - observation.at) / 1000)]] : [];
        metrics(figures, unit.stats, extra);
      } };
    }
    function makeJob(id) {
      let job, mode = "", ackKey = null;
      const title = el("h3"), status = el("span", null, "fh-team-badge");
      status.setAttribute("role", "status");
      const workspace = el("code", null, "fh-team-workspace");
      const error = el("p", null, "fh-team-problem"), meter = el("progress"), count = el("span");
      meter.setAttribute("aria-label", t("workers"));
      const figures = el("dl", null, "fh-team-metrics"), workerGrid = div("fh-team-worker-grid");
      const cards = new Map();
      const reviewCard = unitCard(t("review"), true);
      const answer = el("pre", null, "fh-team-text"), final = fold(t("final"), answer);
      const messageList = el("ol", null, "fh-team-messages"), messages = fold(t("messages"), messageList);
      const target = el("select"), selector = field(t("target"), target);
      const resumeHint = el("p", t("resumeWorker"));
      const acknowledge = checkbox(), confirmation = check(t("ack"), acknowledge);
      acknowledge.onchange = controls;
      const note = textarea(2000, 3), noteLabel = el("span"), noteHint = el("p", t("messageHint"));
      const noteField = add(el("label", null, "fh-team-field"), noteLabel, note);
      const send = Object.assign(el("button", t("send"), "fh-team-primary"), { type: "submit" });
      let previousButton;
      const returnButton = button(t("keep"), () => { changeMode(""); previousButton?.focus(); });
      const compose = add(el("form"), noteField, noteHint, div("fh-team-actions", send, returnButton));
      note.required = true;
      compose.onsubmit = event => {
        event.preventDefault();
        if (!send.disabled && note.value.trim() && ["message", "redirect"].includes(mode)) {
          operate(mode, { text: note.value.trim() }, () => { changeMode(""); target.focus(); });
        }
      };
      const pause = button(t("pause"), () => operate("pause"));
      const resume = button(t("resume"), () => {
        if (!resume.disabled) operate("resume", confirmation.hidden ? {} : { acknowledge: acknowledge.checked });
      });
      const source = el("select");
      const relay = button(t("relay"), () => {
        if (!relay.disabled && source.value) operate("relay", { source: source.value });
      });
      const relayBox = div("fh-team-actions", field(t("source"), source), relay);
      const message = button(t("message"), () => { previousButton = message; changeMode("message"); note.focus(); });
      const redirect = button(t("redirect"), () => {
        previousButton = redirect; changeMode("redirect"); note.focus(); });
      const cancel = button(t("cancel"), () => { changeMode("cancel"); confirmCancel.focus(); }, "fh-team-danger");
      const confirmCancel = button(t("confirmCancel"), () => {
        if (!confirmCancel.disabled) operate("cancel", {}, () => { changeMode(""); title.focus(); });
      }, "fh-team-danger");
      const cancelBox = div("fh-team-actions", confirmCancel,
        button(t("keep"), () => { changeMode(""); cancel.focus(); }));
      target.onchange = () => { acknowledge.checked = false; changeMode(""); };
      function changeMode(next) {
        mode = next;
        note.value = "";
        controls();
      }
      function operate(action, more = {}, done) {
        const body = { action, id, ...more };
        if (target.value) body.worker = target.value;
        if (action === "resume") acknowledge.checked = false;
        mutate(body, done);
      }
      function controls() {
        if (!job) return;
        const worker = job.workers.find(unit => unit.id === target.value);
        const locked = pending || stale || !!job.storage_error || FINISHED.has(job.state) || job.state === "cancelling";
        const eligible = worker ? !FINISHED.has(worker.state) : job.workers.some(unit => !FINISHED.has(unit.state));
        const waiting = job.phase === "waiting";
        const canResume = worker ? !waiting && job.phase !== "stopping" && RESUMABLE.includes(worker.state) : waiting;
        resumeHint.hidden = !!worker || waiting || locked || !job.workers.some(u => RESUMABLE.includes(u.state));
        const units = worker ? [worker] : [...job.workers, ...Object.values(job.stages || {})]
          .filter(u => u.state !== "paused");
        const affected = canResume ? units.filter(u => u.needs_ack && [...RESUMABLE, "queued"].includes(u.state)) : [];
        const key = JSON.stringify([target.value, affected.map(u => [u.id, u.task, u.stats?.attempts, u.worktree])]);
        if (stale || key !== ackKey) { acknowledge.checked = false; ackKey = key; }
        confirmation.hidden = !affected.length || !!job.storage_error || FINISHED.has(job.state);
        acknowledge.disabled = locked;
        target.disabled = pending;
        pause.disabled = locked || (worker ? !eligible || [...RESUMABLE, "stopping"].includes(worker.state) :
          waiting || job.phase === "stopping");
        resume.disabled = locked || !canResume || (!confirmation.hidden && !acknowledge.checked);
        cancel.disabled = locked || (!!worker && !eligible);
        message.disabled = locked || !eligible;
        const reports = job.workers.filter(u => u.state === "completed" && u.result).map(u => [u.id, u.id]);
        choices(source, reports, reports.some(([key]) => key === source.value) ? source.value : reports[0]?.[0] || "");
        relayBox.hidden = !reports.length || !eligible || FINISHED.has(job.state);
        source.disabled = relay.disabled = locked || !eligible || !reports.length;
        redirect.disabled = locked || !worker || !eligible || worker.state === "stopping";
        compose.hidden = mode !== "message" && mode !== "redirect";
        say(noteLabel, t(mode === "redirect" ? "redirectText" : "messageText"));
        noteHint.hidden = mode !== "message";
        note.maxLength = mode === "redirect" ? 500 : 2000;
        send.disabled = mode === "redirect" ? redirect.disabled : message.disabled;
        note.readOnly = pending;
        cancelBox.hidden = mode !== "cancel";
        confirmCancel.disabled = cancel.disabled;
      }
      title.tabIndex = -1;
      const node = add(el("section", null, "fh-team-run"), div("fh-team-run-head", title, status), workspace, error,
        div("fh-team-progress", meter, count), figures, div("fh-team-console", selector,
          div("fh-team-actions", pause, resume, message, redirect, cancel),
          relayBox, resumeHint, confirmation, compose, cancelBox),
        workerGrid, reviewCard.node, final, messages);
      return { id, node, controls, snapshot: () => job, update(snapshot) {
        job = snapshot;
        say(title, job.goal);
        badge(status, job.state);
        workspace.hidden = !job.allow_shell || !job.cwd;
        say(workspace, job.cwd || "");
        say(error, job.storage_error || job.error || "");
        error.hidden = !error.textContent;
        const total = job.workers.length;
        const finished = job.workers.filter(unit => FINISHED.has(unit.state)).length;
        meter.max = Math.max(total, 1);
        meter.value = finished;
        say(count, t("workers") + " · " + qty.format(finished) + "/" + qty.format(total));
        const end = FINISHED.has(job.state) ? job.updated_at : Date.now() / 1000;
        metrics(figures, job.usage, Number.isFinite(end - job.created_at)
          ? [[t("wall"), duration(end - job.created_at)]] : []);
        const entries = job.workers.map(({ id }) => [id, id]);
        choices(target, [["", t("whole")], ...entries],
          entries.some(([id]) => id === target.value) ? target.value : "");
        for (const unit of job.workers) {
          if (!cards.has(unit.id)) {
            const card = unitCard(unit.id);
            cards.set(unit.id, card);
            workerGrid.append(card.node);
          }
          cards.get(unit.id).update(unit);
        }
        reviewCard.update(job.review);
        say(answer, job.result || t("noneYet"));
        const notes = job.messages || [];
        messages.hidden = !notes.length;
        const noteKey = JSON.stringify(notes);
        if (messageList.dataset.render !== noteKey) {
          messageList.dataset.render = noteKey;
          messageList.replaceChildren(...notes.map(note => add(el("li"),
            el("small", (note.source ? note.source + " → " : "") + note.worker_ids.join(", ")), el("p", note.text))));
        }
        controls();
      } };
    }

    const header = add(el("header", null, "fh-team-head"), div("fh-team-row",
      div("fh-team-heading", el("small", t("kicker")), title), button(t("close"), dispose)), el("p", t("intro")),
      div("fh-team-nav", activity, build), loading, actionStatus, actionError);
    add(dialog, header, div("fh-team-scroll", live, builder));
    loadProfile("");
    syncProfiles();
    syncStart();
    show(false);
    document.body.append(dialog);
    dialog.showModal();
    title.focus();
    say(loading, t("loading"));
    pollSoon(0);
  }

  window.FreehandTeams = { open, close };
})();
