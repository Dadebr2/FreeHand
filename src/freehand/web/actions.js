(() => {
  "use strict";

  const copy = {
    title: ["Guided actions", "Ações guiadas"],
    intro: ["Build a command, then review and send it from the conversation.",
      "Monte um comando, depois revise e envie pela conversa."],
    module: ["Module", "Módulo"], action: ["Action", "Ação"], preview: ["Command draft", "Rascunho do comando"],
    draft: ["Insert as draft", "Inserir como rascunho"], close: ["Close", "Fechar"],
    example: ["Use example", "Usar exemplo"],
    blocked: ["Could not insert. An existing draft or a changed session may block insertion.",
      "Não foi possível inserir. Um rascunho existente ou uma mudança de sessão pode impedir a inserção."],
    plan: ["Plan", "Plano"], goal: ["Goal", "Meta"], review: ["Independent review", "Revisão independente"],
    handoff: ["Manual handoff", "Passagem manual"], schedule: ["Schedules", "Agendamentos"],
    browser: ["Browser", "Navegador"], research: ["Research", "Pesquisa"],
    status: ["Show status", "Consultar estado"], setPlan: ["Set or replace plan", "Definir ou substituir plano"],
    add: ["Add a step", "Adicionar etapa"], done: ["Mark step done", "Concluir etapa"],
    renameStep: ["Rename a step", "Renomear etapa"], newStepText: ["New step text", "Novo texto da etapa"],
    reopenStep: ["Reopen a step", "Reabrir etapa"], setGoal: ["Set or replace goal", "Definir ou substituir meta"],
    run: ["Run goal", "Trabalhar na meta"], verify: ["Record evidence", "Registrar evidência"],
    reopenCriterion: ["Reopen a criterion", "Reabrir critério"], requestReview: ["Request review", "Pedir revisão"],
    stage: ["Stage a handoff", "Preparar passagem"], receive: ["Receive a handoff", "Receber passagem"],
    show: ["Show a received handoff", "Consultar passagem recebida"],
    once: ["Preview once", "Prévia: uma vez"], every: ["Preview interval", "Prévia: a cada intervalo"],
    daily: ["Preview daily", "Prévia: diária"], weekly: ["Preview weekly", "Prévia: semanal"],
    history: ["Show history", "Consultar histórico"], pause: ["Pause a schedule", "Pausar agendamento"],
    resume: ["Resume a schedule", "Retomar agendamento"], cancel: ["Cancel a schedule", "Cancelar agendamento"],
    open: ["Open a page", "Abrir página"], links: ["List links", "Listar links"],
    follow: ["Follow a link", "Seguir link"], text: ["Show page text", "Mostrar texto"],
    find: ["Find text", "Localizar texto"], crawl: ["Read up to five pages", "Ler até cinco páginas"],
    clear: ["Clear the current page", "Limpar página atual"], synthesize: ["Synthesize sources", "Sintetizar fontes"],
    steps: ["Steps (one per line)", "Etapas (uma por linha)"], step: ["Step", "Etapa"],
    stepNumber: ["Step number", "Número da etapa"], objective: ["Objective", "Objetivo"],
    criteria: ["Acceptance criteria (one per line)", "Critérios de aceite (um por linha)"],
    iterations: ["Maximum iterations", "Máximo de iterações"], criterion: ["Criterion number", "Número do critério"],
    evidence: ["Observed evidence", "Evidência observada"], model: ["Reviewer model ID", "ID do modelo revisor"],
    effort: ["Effort advertised for the model (optional)", "Esforço oferecido pelo modelo (opcional)"],
    scope: ["Scope and evidence", "Escopo e evidência"],
    target: ["Destination session ID", "ID da sessão de destino"],
    source: ["Source session ID", "ID da sessão de origem"],
    receipt: ["Handoff receipt ID", "ID do recibo da passagem"],
    summary: ["Summary", "Resumo"], handoffStatus: ["Progress", "Andamento"],
    tasks: ["Remaining tasks (one per line, optional)", "Tarefas restantes (uma por linha, opcional)"],
    current: ["Current session:", "Sessão atual:"],
    noSession: ["Open a local session first.", "Abra uma sessão local primeiro."],
    timestamp: ["Date and time (ISO 8601)", "Data e hora (ISO 8601)"], interval: ["Interval", "Intervalo"],
    time: ["Time (HH:MM)", "Hora (HH:MM)"], day: ["Day of week", "Dia da semana"],
    tz: ["Time zone (optional)", "Fuso horário (opcional)"], missed: ["Missed occurrence", "Ocorrência perdida"],
    skip: ["Default window (90 seconds)", "Janela padrão (90 segundos)"],
    latest: ["Allow up to one hour late", "Permitir até uma hora de atraso"],
    tool: ["Allow the scheduled time tool (scheduled_time)", "Permitir a ferramenta de horário (scheduled_time)"],
    prompt: ["Scheduled prompt", "Prompt agendado"], scheduleId: ["Schedule ID", "ID do agendamento"],
    optionalId: ["Schedule ID (optional)", "ID do agendamento (opcional)"],
    url: ["Public HTTPS URL", "URL HTTPS pública"], linkNumber: ["Link number", "Número do link"],
    pageNumber: ["Text page number (optional)", "Número da página de texto (opcional)"],
    phrase: ["Phrase to find", "Trecho a localizar"], question: ["Research question", "Pergunta da pesquisa"],
    urls: ["Public HTTPS URLs (one per line)", "URLs HTTPS públicas (uma por linha)"],
    replacePlan: ["Sending this replaces the plan in this session.",
      "Ao enviar, o plano desta sessão será substituído."],
    renameStepHelp: ["Use the number shown in the plan status. The step keeps its completion status.",
      "Use o número exibido no plano. O estado de conclusão da etapa é mantido."],
    replaceGoal: ["Sending this replaces the goal and its evidence.",
      "Ao enviar, a meta e suas evidências serão substituídas."],
    runHelp: ["The model may change the workspace within the session’s permissions.",
      "O modelo pode alterar o espaço de trabalho dentro das permissões da sessão."],
    verifyHelp: ["Record only evidence you have checked yourself.", "Registre apenas evidências que você conferiu."],
    reviewHelp: ["Use a different model on this connection. Only your scope and evidence go to the reviewer.",
      "Use outro modelo desta conexão. O revisor recebe apenas o escopo e a evidência que você fornecer."],
    handoffHelp: ["Use a different session in the same project. Only the fields below are staged.",
      "Use outra sessão do mesmo projeto. Apenas os campos abaixo serão preparados para a passagem."],
    receiveHelp: ["Copy both IDs from the receipt shown in the source session.",
      "Copie os dois IDs do recibo exibido na sessão de origem."],
    scheduleHelp: ["Send the preview first. Then review the reply and enter its confirmation command yourself.",
      "Envie primeiro a prévia. Para ativar, revise a resposta e digite você mesmo o comando de confirmação."],
    readerHelp: ["Use public HTTPS URLs without confidential data.",
      "Use URLs HTTPS públicas sem dados confidenciais."],
    researchHelp: ["The selected model receives the question and short excerpts from up to five public URLs.",
      "O modelo selecionado recebe a pergunta e trechos de até cinco URLs públicas."],
    required: ["Enter a value.", "Informe um valor."],
    invalid: ["Enter a valid value in the format shown.", "Informe um valor válido no formato indicado."],
    invalidText: ["Check the text length and remove control characters.",
      "Verifique o tamanho do texto e remova caracteres de controle."],
    invalidList: ["Use up to 20 distinct lines, each at most 500 characters.",
      "Use até 20 linhas distintas, com no máximo 500 caracteres cada."],
    invalidUrl: ["Enter a public HTTPS URL on port 443 without credentials.",
      "Informe uma URL HTTPS pública na porta 443 e sem credenciais."],
    invalidUrls: ["Enter one to five public HTTPS URLs, one per line, without credentials.",
      "Informe de uma a cinco URLs HTTPS públicas, uma por linha, sem credenciais."],
    otherSession: ["Enter an ID different from the current session.", "Informe um ID diferente do ID da sessão atual."],
    invalidInterval: ["Use 5 minutes to 31 days, e.g. 15m, 6h, or 7d.",
      "Use de 5 minutos a 31 dias, por exemplo 15m, 6h ou 7d."],
    onceZone: ["Use an offset in the timestamp or enter a time zone in the separate field.",
      "Informe um deslocamento na data ou preencha o fuso horário no campo separado."],
    questionSplit: ["Remove the standalone -- from the question.", "Retire o -- isolado da pergunta."],
  };

  const sessionPattern = /^[A-Za-z0-9][A-Za-z0-9_-]{0,79}$/;
  const receiptPattern = /^[0-9a-f]{32}$/;
  const schedulePattern = /^[0-9a-f]{16}$/;
  const indexPattern = /^(?:[1-9]|1[0-9]|20)$/;
  const offset = /^[+-](?:[01][0-9]|2[0-3]):[0-5][0-9]$/;
  const wallClock = /^(?:[01][0-9]|2[0-3]):[0-5][0-9]$/;
  const modelToken = /^(?!-)[^\s\p{White_Space}\p{C}]+$/u;
  const timeZone = /^[A-Za-z0-9_+.-]+(?:\/[A-Za-z0-9_+.-]+)*$/;
  const count = value => [...value].length;
  const sample = (en, pt) => [en, pt];
  const field = (key, options) => ({ key, ...options });
  const token = (key, pattern, hint, optional = false) => field(key, { pattern, hint, optional });
  const text = (key, limit, example, options) => field(key, { limit, example, ...options });
  const area = (key, limit, example, options) => text(key, limit, example, { multiline: true, ...options });
  const list = (key, example, optional) => field(key, { multiline: true, list: true, example, optional });
  const choice = (key, choices, value) => field(key, { choices, value });
  const same = value => [value, value];
  const spec = (label, head, fields = [], tail = () => "", help) => ({ label, head, fields, tail, help });
  const stepExample = sample("Reproduce the failure", "Reproduzir a falha");
  const stepsExample = sample("Reproduce the failure\nFix the parser", "Reproduzir a falha\nCorrigir o parser");
  const urlExample = same("https://www.iana.org/help/example-domains");
  const stepNumber = token("stepNumber", indexPattern, same("1–20"));
  const criterion = token("criterion", indexPattern, same("1–20"));
  const source = token("source", sessionPattern);
  const target = token("target", sessionPattern);
  const receipt = token("receipt", receiptPattern);

  function urlLooksValid(value) {
    if (count(value) > 2048 || /[\s\\\p{C}]/u.test(value) || /%(?![0-9a-f]{2})/i.test(value)) return false;
    const authority = /^https:\/\/([^/?#]+)([^?#]*)/i.exec(value);
    if (!authority || /[@%]/.test(authority[1]) || authority[1].endsWith(":") || authority[2].startsWith("//")) {
      return false;
    }
    try {
      const parsed = new URL(value);
      return !parsed.port && (parsed.hostname.includes(".") || parsed.hostname.startsWith("["));
    } catch {
      return false;
    }
  }

  function timestampLooksValid(value) {
    const match = /^([2-9][0-9]{3}-[0-9]{2}-[0-9]{2})T([0-9]{2}:[0-9]{2})(:[0-9]{2})?(.*)$/.exec(value);
    if (!match || match[1].startsWith("9999") || !wallClock.test(match[2])) return false;
    const [, date, time, seconds = ":00", zone] = match;
    if (zone && zone !== "Z" && !offset.test(zone)) return false;
    const local = date + "T" + time + seconds;
    const parsed = new Date(local + "Z");
    return !Number.isNaN(parsed.getTime()) && parsed.toISOString().slice(0, 19) === local;
  }

  const weekdays = [
    ["mon", ["Monday", "Segunda-feira"]], ["tue", ["Tuesday", "Terça-feira"]],
    ["wed", ["Wednesday", "Quarta-feira"]], ["thu", ["Thursday", "Quinta-feira"]],
    ["fri", ["Friday", "Sexta-feira"]], ["sat", ["Saturday", "Sábado"]], ["sun", ["Sunday", "Domingo"]],
  ];
  const timeField = field("time", { pattern: wallClock, example: same("08:30") });
  const scheduleOptions = [
    field("tz", { optional: true, hint: same("UTC, +05:30, America/Sao_Paulo"), check(value) {
      if (offset.test(value)) return "";
      return timeZone.test(value) && !value.split("/").some(part => part === "." || part === "..") ? "" : "invalid";
    } }),
    choice("missed", [["skip", "skip"], ["latest", "latest"]]),
    field("tool", { checkbox: true }),
    area("prompt", 4000, sample("Write a date-based riddle.", "Escreva uma charada sobre uma data.")),
  ];
  function schedule(kind, fields, timing) {
    return spec(kind, "/automate preview " + kind, [...fields, ...scheduleOptions], values => {
      const hasOffset = /(?:Z|[+-][0-9]{2}:[0-9]{2})$/.test(values.timestamp || "");
      if (kind === "once" && hasOffset === Boolean(values.tz)) return { key: "tz", error: "onceZone" };
      return timing(values) + (values.tz ? " --tz " + values.tz : "")
        + (values.missed === "latest" ? " --missed latest" : "")
        + (values.tool ? " --tool scheduled_time" : "") + " -- " + values.prompt;
    }, "scheduleHelp");
  }
  const scheduleId = token("scheduleId", schedulePattern);
  const scheduleById = name => spec(name, "/automate " + name, [scheduleId], v => v.scheduleId);
  const readerUrl = field("url", { example: urlExample, check: value => urlLooksValid(value) ? "" : "invalidUrl" });
  const modules = {
    plan: [
      spec("status", "/plan status"),
      spec("setPlan", "/plan set", [list("steps", stepsExample)], v => JSON.stringify(v.steps), "replacePlan"),
      spec("add", "/plan add", [text("step", 500, stepExample)], v => v.step),
      spec("renameStep", "/plan rename", [stepNumber, text("newStepText", 500, stepExample, {
        check: value => value.includes("\n") ? "invalidText" : "",
      })], v => v.stepNumber + " " + v.newStepText, "renameStepHelp"),
      spec("done", "/plan done", [stepNumber], v => v.stepNumber),
      spec("reopenStep", "/plan reopen", [stepNumber], v => v.stepNumber),
    ],
    goal: [
      spec("status", "/goal status"),
      spec("setGoal", "/goal set", [area("objective", 2400,
        sample("Reject empty input", "Rejeitar entradas vazias")), list("criteria", sample(
        "Empty input returns an error\nParser tests pass", "Entrada vazia retorna erro\nTestes do parser passam"))],
      v => JSON.stringify({ objective: v.objective, criteria: v.criteria }), "replaceGoal"),
      spec("run", "/goal run", [choice("iterations", ["1", "2", "3", "4"].map(n => [n, same(n)]), "2")],
        v => v.iterations, "runHelp"),
      spec("verify", "/goal verify", [criterion, area("evidence", 1000, sample(
        "The empty-input fixture returned an error.", "O teste com entrada vazia retornou um erro."))],
      v => v.criterion + " " + v.evidence, "verifyHelp"),
      spec("reopenCriterion", "/goal reopen", [criterion], v => v.criterion),
    ],
    review: [spec("requestReview", "/review --independent", [
      field("model", { limit: 200, pattern: modelToken }),
      field("effort", { limit: 32, pattern: modelToken, optional: true }),
      area("scope", 36000, sample(
        "Scope: does this reject empty strings? Evidence from parser.py:12:\nif not value:\n    raise ValueError()",
        "Escopo: isso rejeita textos vazios? Evidência de parser.py:12:\nif not value:\n    raise ValueError()")),
    ], v => "--model " + v.model + (v.effort ? " --effort " + v.effort : "") + " -- " + v.scope, "reviewHelp")],
    handoff: [
      spec("stage", "/handoff send", [target,
        area("summary", 2400, sample("Parser fix prepared", "Correção do parser preparada")),
        text("handoffStatus", 500, sample("Focused tests passed", "Testes direcionados passaram")),
        list("tasks", sample("Review the regression test", "Revisar o teste de regressão"), true),
      ], v => v.target + " " + JSON.stringify({ summary: v.summary, status: v.handoffStatus, tasks: v.tasks }),
      "handoffHelp"),
      spec("receive", "/handoff receive", [source, receipt], v => v.source + " " + v.receipt, "receiveHelp"),
      spec("show", "/handoff show", [receipt], v => v.receipt),
    ],
    schedule: [
      schedule("every", [field("interval", { example: same("6h"), check(value) {
        const match = /^([1-9][0-9]{0,3})([mhd])$/.exec(value);
        const minutes = match && Number(match[1]) * { m: 1, h: 60, d: 1440 }[match[2]];
        return minutes >= 5 && minutes <= 31 * 1440 ? "" : "invalidInterval";
      } })], v => v.interval),
      schedule("once", [field("timestamp", { example: same("2030-01-07T09:00Z"), check: value =>
        timestampLooksValid(value) ? "" : "invalid" })], v => v.timestamp),
      schedule("daily", [timeField], v => v.time),
      schedule("weekly", [choice("day", weekdays), timeField], v => v.day + " " + v.time),
      spec("status", "/automate status", [token("optionalId", schedulePattern, null, true)], v => v.optionalId),
      ...["history", "pause", "resume", "cancel"].map(scheduleById),
    ],
    browser: [
      spec("open", "/browser open", [readerUrl], v => v.url, "readerHelp"),
      spec("links", "/browser links"),
      spec("follow", "/browser follow", [token("linkNumber", indexPattern, same("1–20"))], v => v.linkNumber),
      spec("text", "/browser text", [token("pageNumber", /^[1-9][0-9]{0,3}$/, same("1"), true)], v => v.pageNumber),
      spec("find", "/browser find", [text("phrase", 200, sample("Example Domain", "Example Domain"))], v => v.phrase),
      spec("crawl", "/browser crawl", [readerUrl], v => v.url, "readerHelp"),
      spec("clear", "/browser clear"),
    ],
    research: [spec("synthesize", "/research", [
      area("question", 2000, sample("What are example domains for?", "Para que servem os domínios de exemplo?"), { check: value =>
        /(?:^|\s)--(?:\s|$)/u.test(value) ? "questionSplit" : "" }),
      field("urls", { multiline: true, urls: true, example: urlExample }),
    ], v => v.question + " -- " + v.urls.join(" "), "researchHelp")],
  };

  const lines = value => value.split("\n").map(line => line.trim()).filter(Boolean);
  function parseField(def, value, sessionId) {
    if (def.checkbox || def.choices) return { value };
    value = value.trim();
    if (!value) return def.optional ? { value: def.list ? [] : "" } : { error: "required" };
    // The backend counts Unicode code points, and structured commands reject unpaired surrogates.
    if (/[\u0000-\u0008\u000b-\u001f\p{Cs}]/u.test(value)
        || def.limit && count(value) > def.limit) return { error: "invalidText" };
    if (def.pattern && !def.pattern.test(value)) return { error: "invalid" };
    if ((def.key === "target" || def.key === "source") && value.toLowerCase() === sessionId.toLowerCase()) {
      return { error: "otherSession" };
    }
    if (def.list) {
      const entries = lines(value);
      if (entries.length > 20 || new Set(entries).size !== entries.length || entries.some(line => count(line) > 500)) {
        return { error: "invalidList" };
      }
      return { value: entries };
    }
    if (def.urls) {
      const entries = lines(value);
      if (entries.length > 5 || !entries.every(urlLooksValid)) return { error: "invalidUrls" };
      return { value: entries };
    }
    const error = def.check?.(value);
    return error ? { error } : { value };
  }

  let active;
  function open({ insert, sessionId, initialModule } = {}) {
    if (typeof insert !== "function") return;
    if (active?.open) {
      active.querySelector("select")?.focus();
      return;
    }
    sessionId = typeof sessionId === "string" && sessionPattern.test(sessionId) ? sessionId : "";
    const lang = /^pt(?:-|$)/i.test(document.documentElement.lang) ? 1 : 0;
    const t = key => (typeof key === "string" ? copy[key] : key)[lang];
    const el = (tag, label, className) => {
      const node = document.createElement(tag);
      if (label) node.textContent = t(label);
      if (className) node.className = className;
      return node;
    };
    const button = (label, click, className = "btn") => {
      const node = el("button", label, className);
      node.type = "button";
      node.addEventListener("click", click);
      return node;
    };
    const labeled = (label, control) => {
      const wrap = el("label");
      wrap.append(el("span", label), control);
      return wrap;
    };
    const options = (select, entries, selected) => {
      select.replaceChildren(...entries.map(([value, label]) => {
        const opt = el("option", label);
        opt.value = value;
        return opt;
      }));
      if (selected !== undefined) select.value = selected;
    };

    const dialog = el("dialog", null, "fh-actions");
    dialog.setAttribute("data-i18n-ignore", "");
    const title = el("h2", "title");
    title.id = "fh-actions-title";
    dialog.setAttribute("aria-labelledby", title.id);
    const heading = el("div", null, "fh-actions-heading");
    heading.append(title, button("close", () => dialog.close()));
    const module = el("select"), action = el("select");
    module.autofocus = true;
    options(module, Object.keys(modules).map(key => [key, key]), initialModule === "browser" ? "browser" : undefined);
    const picker = el("div", null, "fh-actions-grid");
    picker.append(labeled("module", module), labeled("action", action));
    const help = el("p");
    const current = el("p");
    const fields = el("div", null, "fh-actions-grid");
    const preview = el("textarea", null, "fh-actions-command");
    preview.readOnly = true;
    preview.spellcheck = false;
    preview.rows = 2;
    preview.dir = "ltr";
    const notice = el("p");
    notice.setAttribute("role", "status");
    const footer = el("div", null, "fh-actions-footer");
    let inputs = [], selected, command = "";

    function refresh() {
      const values = {};
      let firstError = "";
      const setError = (entry, key) => {
        const { input, error, label } = entry;
        error.textContent = key && key !== "required" ? t(key) : "";
        if (error.textContent) input.setAttribute("aria-invalid", "true");
        else input.removeAttribute("aria-invalid");
        if (key && !firstError) firstError = t(label) + ": " + t(key);
      };
      for (const entry of inputs) {
        const { def, input } = entry;
        const result = parseField(def, def.checkbox ? input.checked : input.value, sessionId);
        values[def.key] = result.value;
        setError(entry, result.error);
      }
      if (module.value === "handoff" && !sessionId) firstError = t("noSession");
      command = "";
      if (!firstError) {
        const tail = selected.tail(values);
        if (typeof tail === "string") command = selected.head + (tail ? " " + tail : "");
        else setError(inputs.find(entry => entry.def.key === tail.key), tail.error);
      }
      preview.value = command;
      notice.textContent = firstError;
      draft.disabled = !command;
    }

    const example = button("example", () => {
      for (const { def, input } of inputs) {
        if (def.example) input.value = t(def.example);
      }
      refresh();
    });
    const draft = button("draft", () => {
      if (!dialog.open || !command) return;
      if (insert(command) === true) dialog.close();
      else notice.textContent = t("blocked");
    }, "btn ink");
    footer.append(example, draft);

    function renderAction() {
      selected = modules[module.value][Number(action.value)];
      help.hidden = !selected.help;
      help.textContent = selected.help ? t(selected.help) : "";
      current.hidden = module.value !== "handoff" || !sessionId;
      current.replaceChildren();
      if (!current.hidden) {
        const id = el("code");
        id.textContent = sessionId;
        current.append(el("span", "current"), id);
      }
      inputs = selected.fields.map((def, i) => {
        const input = el(def.choices ? "select" : def.multiline ? "textarea" : "input");
        const label = def.key;
        if (def.choices) options(input, def.choices, def.value);
        else if (def.checkbox) input.type = "checkbox";
        else {
          if (def.multiline) input.rows = 2;
          else input.type = "text";
          input.placeholder = def.hint || def.example ? t(def.hint || def.example) : "";
          input.autocomplete = "off";
          if (!def.optional) input.required = true;
        }
        const wrap = labeled(label, input);
        if (def.checkbox) wrap.className = "fh-actions-check";
        if (def.multiline || def.checkbox) wrap.classList.add("fh-actions-full");
        const error = el("small", null, "fh-actions-error");
        error.id = "fh-actions-error-" + i;
        wrap.firstElementChild.id = "fh-actions-label-" + i;
        input.setAttribute("aria-labelledby", wrap.firstElementChild.id);
        input.setAttribute("aria-describedby", error.id);
        wrap.append(error);
        input.addEventListener(def.choices || def.checkbox ? "change" : "input", refresh);
        return { def, input, wrap, error, label };
      });
      example.hidden = !inputs.some(({ def }) => def.example);
      fields.replaceChildren(...inputs.map(entry => entry.wrap));
      refresh();
    }

    function renderModule() {
      options(action, modules[module.value].map((item, i) => [String(i), item.label]));
      renderAction();
    }
    module.addEventListener("change", renderModule);
    action.addEventListener("change", renderAction);
    dialog.append(heading, el("p", "intro"), picker, help, current, fields, labeled("preview", preview),
      notice, footer);
    // Keep Desktop shortcuts (including Esc to stop a turn) out of the modal.
    dialog.addEventListener("keydown", event => event.stopPropagation());
    dialog.addEventListener("close", () => {
      dialog.remove();
      if (active === dialog) active = null;
    }, { once: true });
    renderModule();
    document.body.append(dialog);
    active = dialog;
    dialog.showModal();
  }

  window.FreehandActions = { open };
})();
