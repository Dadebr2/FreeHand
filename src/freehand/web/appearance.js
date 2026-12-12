(() => {
  "use strict";

  const KEY = "freehand.appearance.v1";
  const MAX_STATE = 900_000;
  const MAX_IMAGE = 192 * 1024;
  const DEFAULTS = Object.freeze({
    theme: "app", background: "none", first: "#405ca8", second: "#9558a0", image: "",
    intensity: 55, blur: 0, accent: null, contrast: false,
  });
  const root = document.documentElement;
  const system = matchMedia("(prefers-color-scheme: dark)");
  const hex = (value) => typeof value === "string" && /^#[0-9a-f]{6}$/i.test(value) ? value.toLowerCase() : null;
  const choice = (value, values, fallback) => values.includes(value) ? value : fallback;
  const bounded = (value, limit, fallback) => Number.isFinite(value)
    ? Math.max(0, Math.min(limit, Math.round(value))) : fallback;
  const labelOf = (value) => typeof value === "string" ? value.trim().slice(0, 60).trimEnd() : "";
  const safeImage = (value) => typeof value === "string" && value.length <= MAX_IMAGE / 3 * 4 + 23
    && /^data:image\/(webp|jpeg);base64,[a-z0-9+/]+={0,2}$/i.test(value) ? value : "";

  function projectKey(path) {
    if (typeof path !== "string" || !path || path.length > 4096) return null;
    if (/^(?:[a-z]:[/\\]|\\\\)/i.test(path)) {
      return path.replaceAll("/", "\\").replace(/(.)[\\]+$/, "$1").replace(/^([a-z]:)$/i, "$1\\").toLowerCase();
    }
    return path.replace(/\/+$/, "") || "/";
  }

  function prefs(value) {
    const v = value || {};
    const image = safeImage(v.image);
    const background = choice(v.background, ["none", "color", "gradient", "image"], "none");
    return {
      theme: choice(v.theme, ["app", "system", "light", "dark"], "app"),
      background: background === "image" && !image ? "none" : background,
      first: hex(v.first) || DEFAULTS.first, second: hex(v.second) || DEFAULTS.second,
      image: background === "image" ? image : "",
      intensity: bounded(v.intensity, 100, DEFAULTS.intensity), blur: bounded(v.blur, 24, DEFAULTS.blur),
      accent: hex(v.accent), contrast: v.contrast === true,
    };
  }

  function entries(value, normalize) {
    const result = new Map();
    if (Array.isArray(value)) for (const row of value) {
      if (!Array.isArray(row)) continue;
      const key = projectKey(row[0]);
      if (key && row[1] && typeof row[1] === "object") result.set(key, normalize(row[1]));
    }
    return result;
  }

  function read() {
    let v;
    try {
      const raw = localStorage.getItem(KEY);
      if (raw && raw.length <= MAX_STATE) v = JSON.parse(raw);
    } catch { /* A corrupt or inaccessible store should leave the usual appearance usable. */ }
    if (v?.v !== 1) v = {};
    return {
      global: prefs(v.global), projects: entries(v.projects, prefs),
      identities: entries(v.identities, (id) => ({ label: labelOf(id.label), color: hex(id.color) })),
    };
  }

  let state = read(), active = null, currentDialog;
  let appTheme = root.getAttribute("data-theme");
  const themeObserver = new MutationObserver(() => {
    appTheme = root.getAttribute("data-theme");
    paintApp();
  });
  themeObserver.observe(root, { attributeFilter: ["data-theme"] });

  const effective = () => state.projects.get(active) || state.global;
  const darkFor = (p) => {
    const theme = p.theme === "app" ? appTheme : p.theme;
    return theme === "dark" || (theme !== "light" && system.matches);
  };

  function paint(target, p, dark) {
    const bg = p.background === "color" ? "linear-gradient(" + p.first + "," + p.first + ")"
      : p.background === "gradient" ? "linear-gradient(125deg," + p.first + "," + p.second + ")"
      : p.background === "image" && p.image ? 'url("' + p.image + '")' : "";
    target.toggleAttribute("data-fh-background", Boolean(bg) && p.intensity > 0);
    target.toggleAttribute("data-fh-contrast", p.contrast);
    target.toggleAttribute("data-fh-accent", Boolean(p.accent));
    const css = (key, value) => value ? target.style.setProperty(key, value) : target.style.removeProperty(key);
    css("--fh-background", bg);
    css("--fh-opacity", bg ? String(p.intensity / 100 * (dark ? .26 : .18)) : "");
    css("--fh-blur", bg ? p.blur + "px" : "");
    css("--fh-accent", p.accent || "");
  }

  function paintApp() {
    if (themeObserver.takeRecords().length) appTheme = root.getAttribute("data-theme");
    const p = effective();
    const theme = p.theme === "app" ? appTheme : p.theme === "system" ? null : p.theme;
    if (theme !== root.getAttribute("data-theme")) {
      if (theme === null) root.removeAttribute("data-theme");
      else root.setAttribute("data-theme", theme);
      themeObserver.takeRecords();
    }
    paint(root, p, darkFor(p));
    const color = projectColor(active);
    if (color) root.style.setProperty("--fh-project-color", color);
    else root.style.removeProperty("--fh-project-color");
  }

  function apply(cwd) {
    active = projectKey(cwd);
    state = read();
    paintApp();
  }

  function setBaseTheme(theme) {
    appTheme = choice(theme, ["light", "dark"], null);
    themeObserver.takeRecords();
    paintApp();
  }

  function save(scope, edit) {
    const next = read();
    edit(next);
    const data = JSON.stringify({ v: 1, global: next.global, projects: [...next.projects],
      identities: [...next.identities] });
    if (data.length > MAX_STATE) throw new Error("O espaço de personalização acabou. Remova um fundo de imagem.");
    try { localStorage.setItem(KEY, data); }
    catch { throw new Error("Não foi possível salvar no armazenamento local."); }
    state = next;
    paintApp();
    window.dispatchEvent(new CustomEvent("fh-appearance", { detail: { scope } }));
  }

  function projectName(path, original) { return state.identities.get(projectKey(path))?.label || original; }
  function projectColor(path) { return state.identities.get(projectKey(path))?.color || null; }

  // Check raster dimensions before decoding and keep only an image re-encoded by the browser.
  function dimensions(buffer) {
    const b = new DataView(buffer);
    if (b.byteLength >= 24 && b.getUint32(0) === 0x89504e47 && b.getUint32(4) === 0x0d0a1a0a
      && b.getUint32(8) === 13 && b.getUint32(12) === 0x49484452) {
      return [b.getUint32(16), b.getUint32(20)];
    }
    if (b.byteLength >= 4 && b.getUint16(0) === 0xffd8) {
      for (let i = 2; i + 4 < b.byteLength && b.getUint8(i++) === 0xff;) {
        let marker = b.getUint8(i++);
        while (marker === 0xff && i < b.byteLength) marker = b.getUint8(i++);
        if (marker === 0xda || marker === 0xd9 || i + 2 > b.byteLength) break;
        const length = b.getUint16(i);
        if (length < 2 || i + length > b.byteLength) break;
        if ([0xc0, 0xc1, 0xc2].includes(marker) && length >= 8) return [b.getUint16(i + 5), b.getUint16(i + 3)];
        i += length;
      }
    }
    throw new Error("Escolha uma imagem PNG ou JPEG válida.");
  }

  async function prepareImage(file) {
    if (!file.size || file.size > 12 * 1024 * 1024) throw new Error("Escolha uma imagem de até 12 MiB.");
    const bytes = await file.arrayBuffer();
    const [width, height] = dimensions(bytes);
    if (!width || !height || width * height > 24_000_000 || Math.max(width, height) > 8192) {
      throw new Error("A imagem precisa ter até 24 megapixels e até 8.192 px por lado.");
    }
    let bitmap;
    try {
      bitmap = await createImageBitmap(new Blob([bytes]));
      const canvas = document.createElement("canvas");
      let scale = Math.min(1, 1920 / Math.max(bitmap.width, bitmap.height));
      for (let attempt = 0; attempt < 5; attempt++, scale *= .72) {
        canvas.width = Math.max(1, Math.round(bitmap.width * scale));
        canvas.height = Math.max(1, Math.round(bitmap.height * scale));
        canvas.getContext("2d").drawImage(bitmap, 0, 0, canvas.width, canvas.height);
        const webp = canvas.toDataURL("image/webp", .82);
        const encoded = webp.startsWith("data:image/webp;") ? webp : canvas.toDataURL("image/jpeg", .8);
        if (safeImage(encoded)) return encoded;
      }
    } catch { throw new Error("Não foi possível abrir esta imagem."); }
    finally { bitmap?.close(); }
    throw new Error("A imagem ficou grande demais depois de compactar. Escolha uma imagem mais simples.");
  }

  function modal(title, description, body, small = false) {
    if (currentDialog?.open) { currentDialog.querySelector("h2").focus(); return null; }
    const previous = document.activeElement;
    const dialog = document.createElement("dialog");
    dialog.className = "fh-appearance" + (small ? " fh-appearance-rename" : "");
    dialog.lang = "pt-BR";
    dialog.setAttribute("aria-labelledby", "fh-appearance-title");
    dialog.setAttribute("aria-describedby", "fh-appearance-description");
    dialog.innerHTML = '<form><header><div><div class="fh-kicker">PERSONALIZAÇÃO</div>'
      + '<h2 id="fh-appearance-title" tabindex="-1"></h2><p id="fh-appearance-description"></p></div>'
      + '<button class="fh-close" type="button" aria-label="Fechar">×</button></header>'
      + '<div class="fh-body">' + body + '</div><footer>'
      + '<div class="fh-message" role="status" aria-live="polite"></div><div class="fh-actions">'
      + '<button class="fh-restore" type="button">Restaurar padrão</button>'
      + '<button class="fh-cancel" type="button">Cancelar</button>'
      + '<button class="fh-save" type="submit">Salvar</button></div></footer></form>';
    const q = (selector) => dialog.querySelector(selector);
    q("h2").textContent = title;
    q("header p").textContent = description;
    for (const selector of [".fh-close", ".fh-cancel"]) q(selector).onclick = () => dialog.close();
    dialog.addEventListener("close", () => {
      dialog.remove();
      if (currentDialog === dialog) { currentDialog = null; if (previous?.isConnected) previous.focus(); }
    }, { once: true });
    document.body.append(dialog);
    currentDialog = dialog;
    dialog.showModal();
    q("h2").focus();
    return { dialog, q, message: (text) => { q(".fh-message").textContent = text; } };
  }

  const appearanceFields = '<label class="fh-field fh-scope">Aplicar em<select name="scope">'
    + '<option value="global">Visual geral</option><option value="project">Projeto atual</option></select></label>'
    + '<label class="fh-check fh-inherit" hidden><input type="checkbox" name="inherit"> Usar o visual geral</label>'
    + '<fieldset class="fh-fields"><legend class="sr">Opções de aparência</legend><div class="fh-grid">'
    + '<label class="fh-field">Tema<select name="theme"><option value="app">Padrão do aplicativo</option>'
    + '<option value="system">Seguir o sistema</option><option value="light">Claro</option>'
    + '<option value="dark">Escuro</option></select></label>'
    + '<label class="fh-field">Fundo<select name="background"><option value="none">Padrão</option>'
    + '<option value="color">Cor sólida</option><option value="gradient">Gradiente</option>'
    + '<option value="image">Imagem local</option></select></label>'
    + '<label class="fh-field fh-first">Cor do fundo<input type="color" name="first"></label>'
    + '<label class="fh-field fh-second">Segunda cor<input type="color" name="second"></label>'
    + '<label class="fh-field fh-upload">Imagem PNG ou JPEG, até 12 MiB'
    + '<input type="file" name="image" accept="image/png,image/jpeg,.png,.jpg,.jpeg">'
    + '<span class="fh-image-status"></span></label>'
    + '<label class="fh-field fh-range">Intensidade <output for="fh-intensity"></output>'
    + '<input type="range" name="intensity" id="fh-intensity" min="0" max="100"></label>'
    + '<label class="fh-field fh-range">Desfoque <output for="fh-blur"></output>'
    + '<input type="range" name="blur" id="fh-blur" min="0" max="24"></label>'
    + '</div><div class="fh-grid fh-toggles"><label class="fh-check"><input type="checkbox" name="tint">'
    + ' Usar cor de destaque</label><label class="fh-check"><input type="checkbox" name="contrast">'
    + ' Aumentar contraste</label><label class="fh-field fh-accent">Cor de destaque'
    + '<input type="color" name="accent"></label></div></fieldset>'
    + '<div class="fh-preview"><div class="fh-preview-card"><span>PRÉVIA</span>'
    + '<strong>Seu espaço de trabalho</strong><small>Exemplo de texto e destaque</small></div></div>';

  function open() {
    const key = active;
    const ui = modal("Aparência", "Ajuste o visual geral ou dê uma aparência própria ao projeto atual.",
      appearanceFields);
    if (!ui) return;
    const { dialog, q, message } = ui;
    const form = q("form"), field = form.elements;
    const input = (name) => field.namedItem(name);
    const value = (name) => input(name).value;
    const checked = (name) => input(name).checked;
    const scopes = ["global", "project"];
    const draft = { global: { ...state.global }, project: { ...(state.projects.get(key) || state.global) } };
    let scope = "global", inherit = !state.projects.has(key), request = 0, loading = false;
    input("scope").options[1].disabled = !key;
    if (!key) q(".fh-scope").hidden = true;
    const preview = q(".fh-preview");

    function render() {
      const inherited = scope === "project" && inherit;
      const p = inherited ? draft.global : draft[scope];
      q(".fh-fields").disabled = inherited;
      q(".fh-inherit").hidden = scope !== "project";
      input("inherit").checked = inherit;
      for (const name of ["theme", "background", "first", "second", "intensity", "blur"]) input(name).value = p[name];
      input("accent").value = p.accent || "#6b3ff2";
      input("tint").checked = Boolean(p.accent);
      input("contrast").checked = p.contrast;
      q(".fh-first").hidden = !["color", "gradient"].includes(p.background);
      q(".fh-second").hidden = p.background !== "gradient";
      q(".fh-upload").hidden = p.background !== "image";
      q(".fh-accent").hidden = !p.accent;
      for (const name of ["intensity", "blur"]) input(name).closest("label").hidden = p.background === "none";
      q('[for="fh-intensity"]').value = p.intensity + "%";
      q('[for="fh-blur"]').value = p.blur + " px";
      q(".fh-image-status").textContent = p.image ? "Imagem pronta" : "Nenhuma imagem selecionada";
      const dark = darkFor(p);
      preview.dataset.palette = dark ? "dark" : "light";
      paint(preview, p, dark);
      q(".fh-save").disabled = loading;
      dialog.setAttribute("aria-busy", String(loading));
    }

    function stopImport() { request++; loading = false; input("image").value = ""; }
    input("scope").onchange = () => {
      stopImport(); message(""); scope = choice(value("scope"), scopes, "global"); render();
    };
    input("inherit").onchange = () => { stopImport(); message(""); inherit = checked("inherit"); render(); };
    form.addEventListener("input", (event) => {
      if ([input("scope"), input("inherit"), input("image")].includes(event.target)) return;
      if (event.target === input("background")) stopImport();
      const p = draft[scope];
     for (const name of ["theme", "background", "first", "second"]) p[name] = value(name);
      for (const name of ["intensity", "blur"]) p[name] = Number(value(name));
      p.accent = checked("tint") ? hex(value("accent")) : null;
      p.contrast = checked("contrast");
      message("");
      render();
    });
    input("image").onchange = async () => {
      const file = input("image").files[0];
      if (!file) return;
      const id = ++request;
      loading = true;
      message("Preparando imagem…");
      render();
      try {
        const image = await prepareImage(file);
        if (id !== request || !dialog.open) return;
        draft[scope].image = image;
        message("Imagem pronta para salvar.");
      } catch (error) { if (id === request && dialog.open) message(error.message); }
      finally { if (id === request && dialog.open) { stopImport(); render(); } }
    };
    q(".fh-restore").onclick = () => {
      stopImport();
      if (scope === "global") draft.global = { ...DEFAULTS };
      else { draft.project = { ...draft.global }; inherit = true; }
      message("Padrão selecionado. Salve para aplicar.");
      render();
    };
    form.onsubmit = (event) => {
      event.preventDefault();
      if (loading) return;
      const p = draft[scope];
      if (!(scope === "project" && inherit) && p.background === "image" && !p.image) {
        message("Selecione uma imagem para este fundo."); input("image").focus(); return;
      }
      try {
        save(scope, (next) => {
          if (scope === "global") next.global = prefs(p);
          else if (inherit) next.projects.delete(key);
          else next.projects.set(key, prefs(p));
        });
        dialog.close();
      } catch (error) { message(error.message); }
    };
    render();
  }

  function rename(path, original) {
    const key = projectKey(path);
    if (!key) return;
    const ui = modal("Identidade do projeto",
      "Escolha um apelido e uma cor para identificar o projeto nesta interface.",
      '<p class="fh-original"></p><label class="fh-field">Apelido<input type="text" name="label"'
      + ' maxlength="60" autocomplete="off" spellcheck="false"></label><div class="fh-grid">'
      + '<label class="fh-check"><input type="checkbox" name="tint"> Usar cor no projeto</label>'
      + '<label class="fh-field fh-project-swatch">Cor do projeto<input type="color" name="color"></label></div>',
      true);
    if (!ui) return;
    const { dialog, q, message } = ui;
    const form = q("form"), label = q('[name="label"]'), tint = q('[name="tint"]'), color = q('[name="color"]');
    const id = state.identities.get(key);
    q(".fh-original").textContent = original || "Projeto";
    label.value = id?.label || "";
    label.placeholder = "Usar nome original";
    tint.checked = Boolean(id?.color);
    color.value = id?.color || "#6b3ff2";
    const swatch = () => { q(".fh-project-swatch").hidden = !tint.checked; };
    tint.onchange = swatch;
    swatch();
    q(".fh-restore").onclick = () => {
      label.value = ""; tint.checked = false; swatch(); message("Padrão selecionado. Salve para aplicar.");
    };
    form.onsubmit = (event) => {
      event.preventDefault();
      const id = { label: labelOf(label.value), color: tint.checked ? hex(color.value) : null };
      try {
        save("identity", (next) => {
          if (id.label || id.color) next.identities.set(key, id);
          else next.identities.delete(key);
        });
        dialog.close();
      } catch (error) { message(error.message); }
    };
    label.focus();
  }

  system.addEventListener("change", paintApp);
  window.addEventListener("storage", (event) => {
    if (event.key !== KEY && event.key !== null) return;
    state = read();
    paintApp();
    window.dispatchEvent(new CustomEvent("fh-appearance", { detail: { scope: "storage" } }));
  });
  window.FHAppearance = Object.freeze({ open, apply, name: projectName, rename, color: projectColor, setBaseTheme });
  paintApp();
})();
