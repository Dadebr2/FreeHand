(() => {
  "use strict";
  const copy = {
    title: ["Model Lab", "Laboratório de modelos"], close: ["Close", "Fechar"], help: ["How to use", "Como usar"],
    intro: ["Choose a saved connection and enter a model ID or load its catalog.",
      "Escolha uma conexão salva e digite o ID do modelo ou carregue o catálogo."],
    helpProfiles: ["Use a blank task key for the project profile. Use a named key for a task profile.",
      "Deixe a chave em branco para o perfil do projeto. Informe uma chave para criar um perfil de tarefa."],
    helpStart: ["Choose a saved profile to start a new conversation. The lab does not send a message when starting it.",
      "Selecione um perfil salvo para abrir uma nova conversa. O laboratório não envia mensagem ao abrir a sessão."],
    helpCompare: ["The comparison sends only the text you enter. It does not attach conversation history or files.",
      "A comparação envia apenas o texto digitado. Ela não inclui o histórico da conversa nem anexa arquivos."],
    working: ["Working…", "Processando…"], loading: ["Loading project…", "Carregando projeto…"],
    failed: ["Model Lab could not complete the request.", "O laboratório não conseguiu concluir a solicitação."],
    unavailable: ["Model Lab is unavailable.", "O laboratório de modelos está indisponível."],
    selection: ["Model selection", "Seleção de modelo"],
    primary: ["Primary model", "Modelo principal"], fallback: ["Fallback model", "Modelo alternativo"],
    effort: ["Reasoning effort", "Esforço de raciocínio"], connection: ["Connection", "Conexão"],
    catalog: ["Catalog model", "Modelo do catálogo"], modelId: ["Model ID", "ID do modelo"],
    defaultEffort: ["Connection default", "Padrão da conexão"], saved: ["(saved)", "(salvo)"],
    chooseModel: ["Choose a model or type an ID", "Selecione um modelo ou digite um ID"],
    chooseTarget: ["Choose a connection and model ID.", "Selecione uma conexão e informe o ID do modelo."],
    missingConnection: ["The saved connection no longer exists.", "A conexão salva não existe mais."],
    catalogInitial: ["Enter a model ID or load the catalog.", "Digite o ID do modelo ou carregue o catálogo."],
    catalogLoading: ["Loading catalog…", "Carregando catálogo…"],
    catalogError: ["Catalog unavailable; type a model ID.", "Catálogo indisponível. Digite o ID do modelo."],
    catalogSource: ["Catalog source:", "Origem do catálogo:"],
    loadCatalog: ["Load catalog", "Carregar catálogo"], refreshCatalog: ["Refresh catalog", "Atualizar catálogo"],
    confirmCatalog: ["The selected connection may be contacted to list models. Continue?",
      "A conexão selecionada poderá ser consultada para listar modelos. Continuar?"],
    live: ["live", "serviço consultado"], cache: ["cached", "cache"], savedSource: ["saved list", "lista salva"],
    fallbackSource: ["built-in list", "lista interna"], unknownSource: ["unknown", "desconhecida"],
    probeHeading: ["Availability test", "Teste de disponibilidade"],
    confirmProbe: ["Send a fixed short prompt to the selected model? The request may incur charges.",
      "Enviar um texto curto predefinido ao modelo selecionado? A solicitação pode gerar cobrança."],
    probeHelp: ["The test sends a fixed short prompt and may incur charges.",
      "O teste envia um texto curto predefinido e pode gerar cobrança."],
    probe: ["Run availability test", "Testar disponibilidade"],
    task: ["Task key for favorites and profiles (optional)", "Chave da tarefa para favoritos e perfis (opcional)"],
    project: ["Project default", "Padrão do projeto"], taskProfile: ["Task:", "Tarefa:"],
    favorite: ["Save primary as favorite", "Salvar modelo principal como favorito"],
    favorites: ["Favorites", "Favoritos"], noFavorites: ["No favorites saved.", "Nenhum favorito salvo."],
    profiles: ["Project and task profiles", "Perfis do projeto e de tarefa"],
    enableFallback: ["Allow this fallback only before the first request",
      "Permitir o modelo alternativo apenas antes da primeira solicitação"],
    fallbackHelp: ["Choose a different model on the same connection, endpoint and account.",
      "Escolha outro modelo na mesma conexão, no mesmo endereço do serviço e na mesma conta."],
    saveProfile: ["Save profile", "Salvar perfil"], remove: ["Remove", "Remover"],
    profileSaved: ["Profile saved.", "Perfil salvo."], profileRemoved: ["Profile removed.", "Perfil removido."],
    favoriteSaved: ["Favorite saved.", "Favorito salvo."], favoriteRemoved: ["Favorite removed.", "Favorito removido."],
    startHeading: ["New session from a profile", "Nova sessão com perfil"],
    startChoice: ["Saved profile for the new session", "Perfil salvo para a nova sessão"],
    chooseProfile: ["Select a saved profile", "Selecione um perfil salvo"],
    noProfiles: ["Save a project or task profile first.", "Salve primeiro um perfil do projeto ou de tarefa."],
    noStart: ["This host cannot start a session from the lab.", "Este aplicativo não inicia sessões pelo laboratório."],
    start: ["Start new session", "Iniciar nova sessão"],
    startError: ["Could not start the new session.", "Não foi possível iniciar a nova sessão."],
    startCancelled: ["New session canceled.", "Criação da sessão cancelada."],
    profileLoaded: ["Profile loaded into the editor.", "Perfil carregado para edição."],
    favoriteLoaded: ["Favorite loaded into the editor.", "Favorito carregado para edição."],
    compareHeading: ["Compare models", "Comparar modelos"],
    addCompare: ["Add primary to comparison", "Adicionar modelo principal"],
    maxCompare: ["Compare up to four selections.", "Compare até quatro seleções."],
    duplicate: ["Already selected.", "Esse modelo e esforço já foram selecionados."],
    minCompare: ["Add at least two selections.", "Adicione pelo menos duas seleções."],
    compareText: ["Text to send to each selected model", "Texto a enviar para cada modelo selecionado"],
    invalidText: ["Enter comparison text (up to 8192 bytes).", "Digite o texto da comparação (até 8192 bytes)."],
    compareConsent: ["Send only this text to the models above; requests may incur charges",
      "Enviar apenas este texto aos modelos acima. As solicitações podem gerar cobrança"],
    mustConfirm: ["Confirm the selected connections may receive this text.",
      "Confirme o envio do texto às conexões selecionadas."],
    compare: ["Run comparison", "Executar comparação"],
    resultsReady: ["Results are ready below the button.", "Os resultados estão logo abaixo do botão."],
    usage: ["Usage and context", "Uso e contexto"], loadUsage: ["Load project usage", "Carregar uso do projeto"],
    unreported: ["unreported", "não informado"], unmeasured: ["unmeasured", "não medida"],
    latency: ["Latency", "Latência"], input: ["Input", "Entrada"], output: ["Output", "Saída"],
    contextLimit: ["Configured context limit", "Limite de contexto configurado"],
    serviceModel: ["Service reported:", "Modelo informado pelo serviço:"],
    truncated: ["Output was limited.", "A saída foi limitada."],
    requestFailed: ["Request failed", "Falha na solicitação"],
    latestCall: ["Latest model request:", "Última solicitação ao modelo:"],
    unknownModel: ["unknown model", "modelo desconhecido"],
    noContext: ["No context measurement for this conversation.", "Não há medição de contexto para esta conversa."],
    partial: ["Partial history: some journals could not be read in full.",
      "Histórico parcial: alguns registros não puderam ser lidos por completo."],
    noUsage: ["No recorded model calls for this project.", "Não há chamadas a modelos registradas para este projeto."],
    model: ["Model", "Modelo"], calls: ["Calls", "Chamadas"], cached: ["Cached", "Em cache"],
    reasoning: ["Reasoning", "Raciocínio"], withInput: ["with input counts", "com contagem de entrada"],
  };
  const statuses = {
    ok: ["Responded", "Respondeu"], no_output: ["No text received", "Nenhum texto recebido"],
    timeout: ["Deadline elapsed", "Tempo limite excedido"], busy: ["Lab busy", "Laboratório ocupado"],
    unreachable: ["Could not reach the service", "Não foi possível acessar o serviço"],
    invalid_response: ["Invalid service response", "Resposta inválida do serviço"],
    unsupported: ["This connection cannot run isolated model requests", "Esta conexão não aceita chamadas isoladas"],
    credentials: ["Credentials unavailable", "Credenciais indisponíveis"],
    response_too_large: ["Service response exceeded the limit", "A resposta do serviço excedeu o limite"],
    model_not_found: ["Service reported model unavailable", "O serviço informou que o modelo está indisponível"],
  };
  const serverPT = new Map(Object.entries({
    "Connection not found.": "Conexão não encontrada.",
    "Choose a saved connection.": "Escolha uma conexão salva.",
    "Invalid model selection.": "Seleção de modelo inválida.",
    "Enter a model ID (1–512 characters).": "Informe um ID de modelo (de 1 a 512 caracteres).",
    "Enter a task key (1–80 characters).": "Informe uma chave de tarefa (de 1 a 80 caracteres).",
    "Invalid reasoning effort.": "Esforço de raciocínio inválido.",
    "This model does not offer that reasoning effort.": "O modelo não oferece esse nível de esforço de raciocínio.",
    "Model Lab preferences could not be read.": "Não foi possível ler as preferências do laboratório.",
    "Could not save Model Lab preferences.": "Não foi possível salvar as preferências do laboratório.",
    "Save up to 40 favorites per project.": "Salve até 40 favoritos por projeto.",
    "Save up to 50 profiles per project.": "Salve até 50 perfis por projeto.",
    "Fallback must be another model on the same connection, endpoint and account.":
      "Escolha outro modelo na mesma conexão, no mesmo endereço do serviço e na mesma conta.",
    "The profile's connection changed. Review and save the profile again.":
      "A conexão do perfil mudou. Revise o perfil e salve novamente.",
    "The primary failed preflight. This profile has no fallback enabled.":
      "O modelo principal falhou na verificação inicial. O perfil não tem modelo alternativo habilitado.",
    "The fallback's route changed. Review and save the profile again.":
      "A configuração do modelo alternativo mudou. Revise o perfil e salve novamente.",
    "The fallback is also known to be unavailable.": "O modelo alternativo também está indisponível.",
    "Confirm that this sends a model request and may incur charges.":
      "Confirme o envio da solicitação ao modelo. A solicitação pode gerar cobrança.",
    "Choose two to four models to compare.": "Escolha de dois a quatro modelos para comparar.",
    "Choose distinct model and effort combinations.": "Escolha combinações distintas de modelo e esforço.",
    "Enter comparison text (up to 8192 bytes).": copy.invalidText[1],
  }));
  const el = (tag, text) => {
    const node = document.createElement(tag);
    if (text !== undefined) node.textContent = text;
    return node;
  };
  const add = (parent, ...nodes) => { parent.append(...nodes); return parent; };
  const button = (text, action) => Object.assign(el("button", text), { type: "button", onclick: action });
  const field = (title, control) => add(el("label"), el("span", title), control);
  const option = (title, value) => Object.assign(el("option", title), { value });
  const section = (title, ...nodes) => add(el("section"), el("h3", title), ...nodes);
  let dialog, opener;

  async function open(call, startProfile) {
    const prior = dialog;
    if (prior?.open) prior.close();
    else if (!prior || document.activeElement !== document.body) opener = document.activeElement;
    const invoker = opener;
    const pt = /^pt(?:-|$)/i.test(document.documentElement.lang);
    const lang = pt ? 1 : 0;
    const t = key => copy[key][lang];
    const count = value => Number.isFinite(value) ? value.toLocaleString(pt ? "pt-BR" : "en") : t("unreported");
    const effortNames = new Map(Object.entries({ none: "Nenhum", minimal: "Mínimo", low: "Baixo",
      medium: "Médio", high: "Alto", xhigh: "Muito alto", max: "Máximo", ultra: "Ultra" }));
    const effortName = value => pt ? effortNames.get(value) || value : value;
    const errorText = (error, fallback) => {
      if (!error?.message) return t(fallback);
      if (pt && error.code === "gone") {
        return "Não foi possível acessar o servidor do FreeHand. Verifique se está ativo.";
      }
      return (pt && serverPT.get(error.message)) || error.message;
    };
    const view = el("dialog");
    dialog = view;
    view.className = "fh-model-lab";
    view.setAttribute("data-i18n-ignore", "");
    const title = Object.assign(el("h2", t("title")), { id: "fh-model-lab-title", tabIndex: -1 });
    view.setAttribute("aria-labelledby", title.id);
    const panel = el("div");
    const status = Object.assign(el("p", t("loading")), { className: "fh-model-lab-status" });
    status.setAttribute("role", "status");
    status.setAttribute("aria-atomic", "true");
    const help = add(el("details"), el("summary", t("help")), el("p", t("intro")),
      el("p", t("helpProfiles")), el("p", t("helpStart")), el("p", t("helpCompare")));
    const heading = add(el("header"), add(el("div"), title, button(t("close"), () => view.close())), status);
    add(view, heading, help, panel);
    view.addEventListener("close", () => {
      const focus = document.activeElement;
      view.remove();
      if (dialog !== view) return;
      dialog = opener = null;
      if (invoker?.isConnected && (focus === document.body || view.contains(focus))) invoker.focus();
    }, { once: true });
    document.body.append(view);
    view.showModal();
    title.focus();

    let data, pending = false;
    const action = async (control, job, fallback = "failed") => {
      if (pending || !view.open) return;
      pending = true;
      control.setAttribute("aria-disabled", "true");
      status.textContent = t("working");
      try {
        const message = await job();
        if (view.open) status.textContent = message || "";
      } catch (error) {
        if (view.open) status.textContent = errorText(error, fallback);
      } finally {
        pending = false;
        control.removeAttribute("aria-disabled");
      }
    };
    try { data = await call("overview", {}); }
    catch (error) { status.textContent = errorText(error, "unavailable"); return; }
    if (!view.open) return;
    status.textContent = "";
    const connectionName = id => data.connections.find(item => item.id === id)?.name || id;
    const name = ref => connectionName(ref.connection) + " · " + ref.model
      + (ref.effort ? " · " + effortName(ref.effort) : "");
    const profileName = task => task ? t("taskProfile") + " " + task : t("project");
    const profileModels = profile => name(profile.primary) + (profile.fallback ? " → " + name(profile.fallback) : "");

    const primary = picker("primary");
    const secondary = picker("fallback");
    function picker(titleKey) {
      const conn = el("select");
      const model = Object.assign(el("input"), { maxLength: 512, autocomplete: "off" });
      const choices = el("select");
      const effort = el("select");
      const effortField = field(t("effort"), effort);
      const hint = el("small");
      hint.setAttribute("role", "status");
      const available = new Map();
      let revision = 0;
      for (const item of data.connections) conn.append(option(item.name, item.id));
      conn.value = data.active;
      const update = wanted => {
        const row = available.get(model.value.trim());
        const levels = row?.efforts || [];
        effort.replaceChildren(option(t("defaultEffort"), ""), ...levels.map(e => option(effortName(e), e)));
        if (wanted && !levels.includes(wanted)) effort.append(option(effortName(wanted) + " " + t("saved"), wanted));
        effort.value = wanted || "";
        effortField.hidden = !levels.length && !wanted;
        choices.value = row?.id || "";
      };
      const clear = wanted => {
        available.clear();
        choices.replaceChildren(option(t("chooseModel"), ""));
        choices.disabled = true;
        update(wanted);
        hint.textContent = t(conn.value ? "catalogInitial" : "missingConnection");
      };
      const refresh = (control, live) => action(control, async () => {
        const id = conn.value;
        if (!id) throw Error(t("missingConnection"));
        if (!window.confirm(connectionName(id) + "\n\n" + t("confirmCatalog"))) return;
        const before = revision;
        hint.textContent = t("catalogLoading");
        try {
          const result = await call("catalog", { connection: id, refresh: live });
          if (!view.open || conn.value !== id) return;
          available.clear();
          for (const row of result.models) available.set(row.id, row);
          choices.replaceChildren(option(t("chooseModel"), ""), ...[...available.values()].map(row =>
            option(row.name === row.id ? row.id : row.name + " — " + row.id, row.id)));
          choices.disabled = !available.size;
          if (!model.value && revision === before) model.value = result.current || "";
          update(effort.value);
          const source = new Map([["live", "live"], ["cache", "cache"], ["saved", "savedSource"],
            ["fallback", "fallbackSource"]]);
          hint.textContent = t("catalogSource") + " " + t(source.get(result.source) || "unknownSource") + ".";
        } catch (error) {
          if (view.open && conn.value === id) hint.textContent = errorText(error, "catalogError");
        }
      });
      conn.onchange = () => { revision++; model.value = ""; clear(""); };
      model.oninput = () => { revision++; update(""); };
      choices.onchange = () => { if (choices.value) { revision++; model.value = choices.value; update(""); } };
      clear("");
      const load = button(t("loadCatalog"), () => refresh(load, false));
      const reload = button(t("refreshCatalog"), () => refresh(reload, true));
      const buttons = Object.assign(add(el("div"), load, reload), { className: "fh-model-lab-buttons" });
      return {
        group: add(el("fieldset"), el("legend", t(titleKey)), field(t("connection"), conn), field(t("modelId"), model),
          field(t("catalog"), choices), effortField, buttons, hint),
        set(ref) {
          const changedConnection = conn.value !== ref.connection;
          revision++;
          conn.value = ref.connection;
          model.value = ref.model;
          if (changedConnection) clear(ref.effort);
          else update(ref.effort);
        },
        get() {
          if (!conn.value || !model.value.trim()) throw Error(t("chooseTarget"));
          return { connection: conn.value, model: model.value.trim(),
            ...(effort.value ? { effort: effort.value } : {}) };
        },
      };
    }

    const probeResult = el("div");
    const probe = button(t("probe"), () => action(probe, async () => {
      const target = primary.get();
      if (!window.confirm(name(target) + "\n\n" + t("confirmProbe"))) return;
      const result = await call("probe", { target, confirm: true });
      renderResults(probeResult, result.items);
      return t("resultsReady");
    }));
    const favorites = el("ul");
    const emptyFavorites = el("p", t("noFavorites"));
    const task = Object.assign(el("input"), { maxLength: 80, placeholder: t("project"), autocomplete: "off" });
    const favorite = button(t("favorite"), () => action(favorite, async () => {
      data = await call("favorite", { target: primary.get(), enabled: true, task: task.value.trim() });
      saved();
      return t("favoriteSaved");
    }));
    const profiles = el("ul");
    const allow = Object.assign(el("input"), { type: "checkbox" });
    const fallbackHelp = el("p", t("fallbackHelp"));
    const updateFallback = () => { secondary.group.hidden = fallbackHelp.hidden = !allow.checked; };
    allow.onchange = updateFallback;
    updateFallback();
    const save = button(t("saveProfile"), () => action(save, async () => {
      data = await call("profile", { task: task.value.trim(), primary: primary.get(),
        fallback: allow.checked ? secondary.get() : null, allow_failover: allow.checked });
      saved();
      return t("profileSaved");
    }));

    const profileSelect = el("select");
    const profileSummary = Object.assign(el("p"), { id: "fh-model-lab-profile-summary" });
    profileSelect.setAttribute("aria-describedby", profileSummary.id);
    profileSummary.setAttribute("aria-live", "polite");
    const canStart = typeof startProfile === "function";
    const chosenProfile = () => data.profiles.find(profile => profileSelect.value === "profile:" + profile.task);
    const start = button(t("start"), () => action(start, async () => {
      const profile = chosenProfile();
      if (!canStart || !profile) return;
      const opened = await startProfile(profile.task);
      if (opened === true) {
        if (view.open) view.close();
        return;
      }
      return t("startCancelled");
    }, "startError"));
    start.className = "fh-model-lab-primary";
    function showSelectedProfile() {
      const profile = chosenProfile();
      start.disabled = !canStart || !profile;
      profileSelect.disabled = !canStart || !data.profiles.length;
      profileSummary.textContent = !canStart ? t("noStart") : !data.profiles.length ? t("noProfiles")
        : profile ? profileModels(profile) : t("helpStart");
    }
    profileSelect.onchange = showSelectedProfile;
    function saved() {
      emptyFavorites.hidden = !!data.favorites.length;
      favorites.replaceChildren(...data.favorites.map(({ task: scope, ...ref }) => {
        const remove = button(t("remove"), () => action(remove, async () => {
          data = await call("favorite", { target: ref, task: scope || "", enabled: false });
          if (document.activeElement === remove) favorite.focus();
          saved();
          return t("favoriteRemoved");
        }));
        remove.setAttribute("aria-label", t("remove") + ": " + name(ref) + " · " + profileName(scope));
        const load = button(name(ref), () => {
          task.value = scope || "";
          primary.set(ref);
          if (!pending) status.textContent = t("favoriteLoaded");
        });
        return add(el("li"), load, el("span", profileName(scope)), remove);
      }));
      profiles.replaceChildren(...data.profiles.map(profile => {
        const load = button(profileName(profile.task), () => {
          task.value = profile.task;
          primary.set(profile.primary);
          allow.checked = !!profile.fallback;
          if (profile.fallback) secondary.set(profile.fallback);
          updateFallback();
          if (!pending) status.textContent = t("profileLoaded");
        });
        const remove = button(t("remove"), () => action(remove, async () => {
          data = await call("delete-profile", { task: profile.task });
          if (document.activeElement === remove) save.focus();
          saved();
          return t("profileRemoved");
        }));
        remove.setAttribute("aria-label", t("remove") + ": " + profileName(profile.task));
        return add(el("li"), load, el("span", profileModels(profile)), remove);
      }));
      const previous = profileSelect.value;
      profileSelect.replaceChildren(option(t("chooseProfile"), ""), ...data.profiles.map(profile =>
        option(profileName(profile.task), "profile:" + profile.task)));
      profileSelect.value = data.profiles.some(profile => previous === "profile:" + profile.task) ? previous : "";
      showSelectedProfile();
    }
    saved();

    const selected = [];
    const candidates = el("ol");
    const consent = Object.assign(el("input"), { type: "checkbox" });
    const addCandidate = button(t("addCompare"), () => action(addCandidate, async () => {
      const ref = primary.get();
      if (selected.length === 4) throw Error(t("maxCompare"));
      if (selected.some(item => item.connection === ref.connection && item.model === ref.model
        && item.effort === ref.effort)) throw Error(t("duplicate"));
      selected.push(ref);
      showCandidates();
    }));
    function showCandidates() {
      consent.checked = false;
      candidates.replaceChildren(...selected.map((ref, index) => {
        const remove = button(t("remove"), () => {
          selected.splice(index, 1);
          if (document.activeElement === remove) addCandidate.focus();
          showCandidates();
        });
        remove.setAttribute("aria-label", t("remove") + ": " + name(ref));
        return add(el("li"), el("span", name(ref)), remove);
      }));
    }
    const prompt = Object.assign(el("textarea"), { rows: 4, maxLength: 8192 });
    prompt.oninput = () => { consent.checked = false; };
    const comparison = el("div");
    const compare = button(t("compare"), () => action(compare, async () => {
      if (selected.length < 2) throw Error(t("minCompare"));
      const input = prompt.value;
      if (!input.trim() || /[\uD800-\uDFFF]/u.test(input) || new TextEncoder().encode(input).length > 8192) {
        throw Error(t("invalidText"));
      }
      if (!consent.checked) throw Error(t("mustConfirm"));
      consent.checked = false;
      const result = await call("compare", { targets: [...selected], prompt: input, confirm: true });
      renderResults(comparison, result.items);
      return t("resultsReady");
    }));
    const output = el("div");
    const stats = button(t("loadUsage"), () => action(stats, async () => {
      renderUsage(output, await call("usage", {}));
      return t("resultsReady");
    }));
    add(panel,
      section(t("startHeading"), field(t("startChoice"), profileSelect), profileSummary, start),
      section(t("selection"), primary.group),
      section(t("profiles"), field(t("task"), task), field(t("enableFallback"), allow), fallbackHelp,
        secondary.group, save, profiles),
      section(t("favorites"), favorite, emptyFavorites, favorites),
      section(t("probeHeading"), el("p", t("probeHelp")), probe, probeResult),
      section(t("compareHeading"), addCandidate, candidates, field(t("compareText"), prompt),
        field(t("compareConsent"), consent), compare, comparison),
      section(t("usage"), stats, output));

    function renderResults(host, items) {
      host.className = "fh-model-lab-results";
      host.replaceChildren(...items.map(row => {
        const label = Object.hasOwn(statuses, row.status) ? statuses[row.status][lang]
          : row.http_status ? "HTTP " + row.http_status : t("requestFailed");
        const latency = row.latency_ms == null ? t("unmeasured") : count(row.latency_ms) + " ms";
        const card = add(el("article"), el("h4", name(row.target)), el("p", label), el("p",
          t("latency") + ": " + latency + " · " + t("input") + ": " + count(row.input_tokens)
          + " · " + t("output") + ": " + count(row.output_tokens)
          + " · " + t("contextLimit") + ": " + count(row.context_window)));
        if (row.reported_model && row.reported_model !== row.target.model) {
          card.append(el("p", t("serviceModel") + " " + row.reported_model));
        }
        if (row.truncated) card.append(el("small", t("truncated")));
        if (row.text) card.append(el("pre", row.text));
        return card;
      }));
    }
    function renderUsage(host, state) {
      const context = state.context;
      host.replaceChildren(el("p", context
        ? t("latestCall") + " " + (context.model || t("unknownModel")) + " · " + t("input") + ": "
          + count(context.input_tokens) + " · " + t("contextLimit") + ": " + count(context.limit_tokens)
        : t("noContext")));
      if (state.partial) host.append(el("small", t("partial")));
      if (!state.models.length) { host.append(el("p", t("noUsage"))); return; }
      const table = el("table");
      const columns = ["model", "calls", "input", "output", "cached", "reasoning"];
      const head = add(el("thead"), add(el("tr"), ...columns.map(key =>
        Object.assign(el("th", t(key)), { scope: "col" }))));
      const body = add(el("tbody"), ...state.models.map(row => {
        const label = [row.model, row.provider, row.connection].filter(Boolean).join(" · ");
        const measured = row.measured_calls === row.calls ? count(row.calls)
          : count(row.calls) + " (" + count(row.measured_calls) + " " + t("withInput") + ")";
        const values = [row.input_tokens, row.output_tokens, row.cached_tokens, row.reasoning_tokens];
        return add(el("tr"), Object.assign(el("th", label), { scope: "row" }), el("td", measured),
          ...values.map(n => el("td", count(n))));
      }));
      const scroll = add(el("div"), add(table, head, body));
      scroll.className = "fh-model-lab-table";
      scroll.tabIndex = 0;
      scroll.setAttribute("role", "region");
      scroll.setAttribute("aria-label", t("usage"));
      host.append(scroll);
    }
  }

  window.FreehandModelLab = { open };
})();
