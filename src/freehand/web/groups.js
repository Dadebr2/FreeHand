// Group metadata stays in the desktop workbench. A transfer ends at an editable draft.
(() => {
  "use strict";
  const states = { open: "A fazer", waiting: "Aguardando você", blocked: "Bloqueada", done: "Concluída" };
  const title = m => m?.title || "Sem título";
  const byId = (g, id) => g.members.find(m => m.id === id);
  const ordered = g => [...g.members].sort((a, b) => Number(b.id === g.lead) - Number(a.id === g.lead));
  const blocked = (g, m) => m.needs && byId(g, m.needs)?.status !== "done";
  const status = (g, m) => m.missing ? "Indisponível" : m.busy ? "Em execução" :
    m.archived ? "Arquivada" : blocked(g, m) ? "Bloqueada" : states[m.status];
  const node = (tag, cls, ...parts) => {
    const el = document.createElement(tag);
    el.className = cls;
    el.append(...parts);
    return el;
  };
  const bar = (...parts) => node("div", "fg-bar", ...parts);
  const note = text => node("p", "", text);
  const field = (label, control) => node("label", "fg-field", label, control);
  const select = (items, value) => {
    const el = node("select", "");
    for (const [id, name] of items) el.add(new Option(name, id, false, id === value));
    return el;
  };
  const btn = (text, action, cls = "") => {
    const b = node("button", cls, text);
    b.type = "button";
    b.addEventListener("click", async () => {
      b.disabled = true;
      try { await action(); } catch (e) { report(e); } finally { b.disabled = false; }
    });
    return b;
  };

  let host, panel, content, error, board = { groups: [], revision: -1 };
  const request = (action, data = {}) => host.api("/api/workbench/groups", { revision: board.revision, action, ...data });
  const report = e => {
    if (!panel.open) return host.toast(e.message);
    error.textContent = e.message;
    if (e.httpStatus === 409) error.append(btn("Atualizar", () => open()));
  };
  async function sync(action = "list", data) {
    const next = await request(action, data);
    if (next.revision >= board.revision) {
      board = next;
      sidebar();
    }
    return next;
  }
  function sidebar() {
    const box = document.getElementById("group-list");
    const query = host.filter().toLowerCase();
    const rows = new Map(host.sessions().map(s => [s.id, s]));
    box.replaceChildren();
    for (const g of board.groups) {
      if (query && !g.name.toLowerCase().includes(query)) continue;
      const head = btn(g.name, () => open(g.id), "fg-name");
      head.title = g.name;
      const branch = node("div", "fg-branch");
      const key = "freehand.groupFold." + g.id;
      const collapse = () => {
        const folded = localStorage.getItem(key) === "1" && !query;
        branch.hidden = folded;
        fold.textContent = folded ? "›" : "⌄";
        fold.setAttribute("aria-expanded", String(!folded));
      };
      const fold = btn("⌄", () => {
        localStorage.setItem(key, branch.hidden ? "0" : "1");
        collapse();
      }, "fg-fold");
      fold.setAttribute("aria-label", "Recolher ou expandir " + g.name);
      collapse();
      const line = bar(fold, head, node("small", "", String(g.members.length)));
      line.ondragover = e => {
        if (!e.dataTransfer.types.includes("application/x-freehand-session")) return;
        e.preventDefault();
        line.classList.add("fg-over");
      };
      line.ondragleave = () => line.classList.remove("fg-over");
      line.ondrop = async e => {
        const sid = e.dataTransfer.getData("application/x-freehand-session");
        if (!sid) return;
        e.preventDefault();
        e.stopPropagation();
        line.classList.remove("fg-over");
        try { await sync("add", { id: g.id, sid }); } catch (err) { report(err); }
      };
      for (const m of ordered(g)) {
        const live = rows.get(m.id) || m;
        if (live.archived && !query) continue;
        const b = btn(title(live), () => host.visit(m.id), "fg-member");
        b.title = title(live) + " · " + status(g, { ...m, ...live });
        b.disabled = Boolean(m.missing);
        b.classList.toggle("fg-current", host.current() === m.id);
        b.prepend(node("span", live.busy ? "fg-running" : "", m.id === g.lead ? "◆" : "•"));
        const count = g.deliveries.filter(d => !d.superseded && d.target === m.id).length;
        const entry = bar(b);
        if (count) {
          const jump = btn("↓ " + count, async () => {
            await open(g.id);
            for (const tray of panel.querySelectorAll(".fg-tray")) {
              if (tray.dataset.target === m.id) tray.scrollIntoView({ block: "center" });
            }
          }, "fg-incoming");
          jump.setAttribute("aria-label", "Entregas para " + title(live));
          jump.title = jump.getAttribute("aria-label");
          entry.append(jump);
        }
        branch.append(entry);
      }
      box.append(line, branch);
    }
    box.hidden = !box.childElementCount;
  }

  function page(name, ...body) {
    error.textContent = "";
    content.replaceChildren(node("h2", "", name), ...body);
    content.scrollTop = 0;
    if (!panel.open) panel.showModal();
  }
  const back = g => btn("Voltar", () => g ? show(g) : list());
  async function open(id, sid) {
    await sync();
    const g = board.groups.find(x => x.id === id);
    if (sid) list(sid);
    else if (g) show(g);
    else list();
  }
  function list(sid) {
    const choices = board.groups.filter(g => !sid || !byId(g, sid));
    page(sid ? "Adicionar ao grupo" : "Grupos",
      note("Organize sessões por objetivo. Cada conversa conserva seu modelo, seus arquivos e seu histórico."),
      ...choices.map(g => btn(g.name + " · " + g.members.length, async () => {
        if (sid) await change(g, "add", { sid });
        else show(g);
      }, "fg-choice")), btn("Criar grupo", () => naming(null, sid), "fg-primary"));
    if (!choices.length && sid) naming(null, sid);
  }
  function naming(g, sid) {
    const name = node("input", "");
    name.type = "text";
    name.maxLength = 100;
    name.value = g?.name || "";
    name.placeholder = "Ex. Revisão da entrega";
    const submit = btn(g ? "Salvar" : "Criar grupo", async () => {
      if (g) await change(g, "rename", { name: name.value });
      else {
        const result = await sync("create", { name: name.value, sid });
        show(result.groups.at(-1));
      }
    }, "fg-primary");
    page(g ? "Renomear grupo" : "Novo grupo", field("Objetivo do grupo", name), bar(back(g), submit));
    name.onkeydown = e => { if (e.key === "Enter") submit.click(); };
    name.focus();
  }
  async function change(g, action, data = {}) {
    if (!board.groups.includes(g)) throw new Error("Reabra o grupo para atualizar as sessões.");
    const result = await sync(action, { id: g.id, ...data });
    if (action === "delete") list();
    else show(result.groups.find(x => x.id === g.id));
  }
  function confirm(g, action, text, run) {
    page(action, note(text), bar(back(g), btn("Confirmar", run, "fg-primary")));
  }
  function show(g) {
    const cards = ordered(g).map(m => {
      const tag = node("small", "fg-state", status(g, m));
      if (m.status === "done" && !m.busy) tag.classList.add("fg-ok");
      const top = bar(node("strong", "", title(m)), tag);
      const card = node("article", "", top);
      if (m.id === g.lead) top.prepend(node("small", "fg-lead", "Principal"));
      if (m.folder) card.append(note(m.folder));
      if (m.task) card.append(node("div", "fg-task", m.task));
      if (m.needs) card.append(note("Depende de " + title(byId(g, m.needs))));
      const buttons = bar();
      if (!m.missing) {
        buttons.append(btn("Abrir", () => visit(m)), btn(m.task ? "Editar tarefa" : "Definir tarefa", () => task(g, m)));
        if (m.id !== g.lead) buttons.append(btn("Tornar principal", () => change(g, "lead", { sid: m.id })));
        if (m.folder && g.members.some(x => x.id !== m.id && x.folder === m.folder))
          buttons.append(btn("Publicar entrega", () => publish(g, m)));
      }
      buttons.append(btn("Remover", () => confirm(g, "Retirar sessão", "Manter a conversa e retirar do grupo " +
        title(m) + " e as referências às suas entregas?", () => change(g, "remove", { sid: m.id })), "fg-danger"));
      card.append(buttons);
      return card;
    });
    const menu = select([["", "Ações do grupo"], ["rename", "Renomear"], ["pin", "Fixar sessões"],
      ["unpin", "Desafixar sessões"], ["archive", "Arquivar sessões"], ["reopen", "Reabrir sessões"],
      ["delete", "Desagrupar"]]);
    menu.onchange = () => {
      if (menu.value === "rename") naming(g);
      else if (menu.value === "delete") confirm(g, "Desagrupar", "Remover o grupo e manter todas as conversas?",
        () => change(g, "delete"));
      else if (menu.value) batch(g, menu.value, menu.selectedOptions[0].text);
    };
    const done = g.members.filter(m => m.status === "done").length;
    page(g.name, bar(btn("Todos os grupos", () => list()), menu),
      bar(node("strong", "", done + " de " + cards.length + " concluídas"),
        btn("Adicionar sessão", () => add(g)), btn("Nova sessão", () => fresh(g), "fg-primary")),
      ...(cards.length ? cards : [note("Adicione a primeira sessão para coordenar este grupo.")]));
    if (g.deliveries.length) inbox(g);
    const progress = node("progress", "");
    progress.max = cards.length || 1;
    progress.value = done;
    progress.setAttribute("aria-label", "Progresso do grupo");
    content.children[2].after(progress);
  }
  async function visit(m) {
    panel.close();
    if (!await host.visit(m.id)) throw new Error("Não foi possível abrir a sessão.");
  }
  function add(g) {
    const choices = host.sessions().filter(m => !byId(g, m.id));
    page("Adicionar sessão", back(g), note("Você também pode arrastar uma conversa para o nome do grupo."),
      ...choices.map(m => btn(title(m) + " · " + m.project, () => change(g, "add", { sid: m.id }), "fg-choice")));
  }
  function fresh(g) {
    const name = node("input", "");
    name.type = "text";
    name.placeholder = "Ex. Testes";
    page("Nova sessão", note(host.folder() || "Sem projeto"), field("Nome da sessão", name),
      bar(back(g), btn("Criar sessão", async () => {
        if (!name.value.trim()) throw new Error("Informe o nome da sessão.");
        panel.close();
        const sid = await host.create(name.value.trim());
        if (sid) {
          await change(g, "add", { sid });
        }
      }, "fg-primary")));
  }
  function batch(g, action, name) {
    const pin = action === "pin" || action === "unpin";
    const on = action === "archive" || action === "pin";
    const members = g.members.filter(m => !m.missing && !m.busy &&
      (pin ? !m.archived && m.pinned !== on : m.archived !== on));
    if (!members.length) return page(name, note("Nenhuma sessão ociosa para alterar."), back(g));
    confirm(g, name, members.map(title).join("\n"), async () => {
      let count = 0;
      try {
        for (const m of members) {
          await host.flag(m.id, pin ? "pinned" : "archived", on);
          count++;
        }
      } finally {
        await host.refresh();
        await open(g.id);
        host.toast(count + " de " + members.length + " sessões alteradas.");
      }
    });
  }
  function task(g, m) {
    const text = node("textarea", "");
    text.value = m.task;
    text.maxLength = 2000;
    const needs = select([["", "Sem dependência"], ...g.members.filter(x => !x.missing && x.id !== m.id)
      .map(x => [x.id, title(x)])], m.needs);
    const state = select(Object.entries(states), m.status);
    page(title(m), field("Tarefa", text), field("Depende de", needs), field("Estado", state),
      note("Salvar mantém a tarefa no painel. O rascunho pode ser revisado antes do envio."),
      bar(back(g), btn("Salvar tarefa", () => change(g, "assign", { sid: m.id, task: text.value,
        needs: needs.value, status: state.value }), "fg-primary")));
    if (m.task && !blocked(g, m)) content.append(btn("Usar tarefa salva no rascunho", async () => {
      const preview = await request("list");
      if (preview.revision !== board.revision) throw new Error("A tarefa mudou. Atualize o painel.");
      await visit(m);
      host.insert(m.id, "Tarefa do grupo\n" + m.task);
    }));
  }
  function excerpt(text, caption) {
    const area = node("textarea", "");
    area.value = text;
    area.readOnly = true;
    const info = note("");
    const read = () => area.selectionStart === area.selectionEnd ? text :
      text.slice(area.selectionStart, area.selectionEnd);
    const count = () => { info.textContent = read().length + " caracteres selecionados"; };
    area.onselect = area.onkeyup = area.onmouseup = count;
    count();
    return { box: field(caption, area), info, read };
  }
  async function publish(g, m) {
    const dest = ordered(g).filter(x => x.folder === m.folder && x.id !== m.id && !x.missing);
    const target = select(dest.map(x => [x.id, title(x)]));
    const source = await request("source", { id: g.id, sid: m.id, target: target.value });
    const cut = excerpt(source.text, "Última resposta de " + title(m));
    page("Publicar entrega", field("Destino no mesmo projeto", target), cut.box, cut.info,
      note("Selecione um trecho ou use a resposta inteira. Uma nova entrega substitui a anterior para esse destino."),
      bar(back(g), btn("Publicar", () => change(g, "publish", { sid: m.id, target: target.value,
        ref: source.ref, snippet: cut.read() }), "fg-primary")));
  }
  function inbox(g) {
    const targets = ordered(g).filter(m => g.deliveries.some(d => d.target === m.id && !d.superseded));
    for (const m of targets) {
      const list = g.deliveries.filter(d => d.target === m.id);
      const tray = node("article", "fg-tray", node("strong", "", "Entregas para " + title(m)));
      tray.dataset.target = m.id;
      const checks = [];
      for (const item of list.slice().reverse()) {
        const source = byId(g, item.source);
        const check = node("input", "");
        check.type = "checkbox";
        check.disabled = Boolean(item.superseded || source.missing || m.missing);
        const date = new Date(item.date * 1000).toLocaleString("pt-BR");
        const tag = item.superseded ? "Substituída" : item.size + " caracteres";
        const row = node("label", "fg-pick", check, title(source), node("small", "", date + " · " + tag));
        const line = bar(row);
        if (!item.superseded && !source.missing) line.append(btn("Abrir origem", async () => {
          await request("preview", { id: g.id, sid: m.id, selected: [item.id] });
          await visit(source);
        }));
        tray.append(line);
        checks.push({ item, check });
      }
      tray.append(btn(m.id === g.lead ? "Consolidar selecionadas" : "Revisar selecionadas", () =>
        preview(g, m, checks.filter(x => x.check.checked).map(x => x.item))));
      content.append(tray);
    }
  }
  async function preview(g, m, choices) {
    const params = { id: g.id, sid: m.id, selected: choices.map(x => x.id) };
    const { items } = await request("preview", params);
    const cuts = items.map((text, i) => excerpt(text, title(byId(g, choices[i].source))));
    page("Revisar entregas", note("Destino · " + title(m)),
      note("Selecione o trecho de cada entrega. Se não selecionar nada, será usado todo o texto exibido."),
      ...cuts.flatMap(c => [c.box, c.info]), bar(back(g), btn("Inserir no rascunho", async () => {
        const parts = cuts.map(c => c.read());
        const verified = await request("preview", params);
        if (parts.some((p, i) => !p.trim() || !verified.items[i].includes(p))) throw new Error("Confira os trechos.");
        await visit(m);
        const blocks = parts.map((part, i) => {
          const item = choices[i];
          const origin = title(byId(g, item.source));
          return origin + " · " + new Date(item.date * 1000).toLocaleString("pt-BR") + "\n" + part;
        });
        host.insert(m.id, "Entregas selecionadas\n\n" + blocks.join("\n\n"));
      }, "fg-primary")));
  }
  function init(bridge) {
    host = bridge;
    panel = node("dialog", "fh-groups");
    panel.setAttribute("aria-label", "Grupos");
    panel.dataset.i18nIgnore = "";
    panel.onkeydown = e => e.stopPropagation();
    content = node("div", "fg-content");
    error = node("div", "fg-error");
    error.setAttribute("role", "alert");
    const close = btn("×", () => panel.close(), "fg-close");
    close.setAttribute("aria-label", "Fechar");
    panel.append(bar(node("small", "", "GRUPOS"), close), content, error);
    document.body.append(panel);
    document.getElementById("groups").onclick = () => open().catch(report);
    sync().catch(report);
  }
  const matches = q => board.groups.filter(g => g.name.toLowerCase().includes(q))
    .map(g => ({ label: g.name, detail: "Grupo", run: () => open(g.id).catch(report) }));
  window.FHGroups = { init, open, matches, sidebar: () => { if (host) sidebar(); } };
})();
