const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const test = require('node:test');
const vm = require('node:vm');
const repo = process.argv[2] || process.cwd();
const read = name => fs.readFileSync(path.join(repo, name), 'utf8');
const source = read('src/freehand/web/i18n.js');
const native = require(path.join(repo, 'desktop/localization.js'));

function renderer() {
  const callbacks = [], sent = [];
  const element = (initial = {}, excluded = false) => {
    const attrs = new Map(Object.entries(initial));
    return { matches: () => false, closest: () => excluded, getAttribute: k => attrs.get(k) ?? null,
      setAttribute: (k, v) => attrs.set(k, v), removeAttribute: k => attrs.delete(k) };
  };
  const button = element({title:'Open', 'aria-label':'Copy'});
  const protectedButton = element({title:'Open'}, true);
  const visible = { nodeValue: ' New conversation ', parentElement: button };
  const conversation = { nodeValue: 'Close', parentElement: protectedButton };
  const root = Object.assign(element({'aria-label':'Settings'}), { querySelectorAll: () => [button, protectedButton] });
  const document = { body: {}, documentElement: { lang:'en' }, querySelectorAll: () => [root],
    createTreeWalker() {
      const nodes = [visible, conversation];
      return { nextNode() { this.currentNode = nodes.shift(); return this.currentNode; } };
    } };
  let change, observed;
  const MutationObserver = class { constructor(fn) { change = fn; } observe(_, options) { observed = options; } };
  const window = { freehandDesktop: { setLanguage: x => sent.push(x) } };
  vm.runInNewContext(source, { window, document, MutationObserver, NodeFilter: { SHOW_TEXT:4 },
    requestAnimationFrame: fn => callbacks.push(fn) });
  return { window, document, button, protectedButton, visible, conversation, root, sent, observed,
    flush() { change(); while (callbacks.length) callbacks.shift()(); } };
}

test('Português (Brasil) is offered and language changes update text and accessibility attributes', () => {
  const r = renderer();
  const {window: w, document: d, button: b} = r;
  assert.equal(JSON.stringify(w.freehandLanguages.at(-1)), '["pt-BR","Português (Brasil)"]');
  assert.equal(w.freehandLanguages.length, 3);
  w.freehandLanguage('pt-BR');
  assert.equal(d.documentElement.lang, 'pt-BR');
  assert.equal(r.visible.nodeValue, ' Nova conversa ');
  assert.equal(b.getAttribute('title'), 'Abrir');
  assert.equal(b.getAttribute('aria-label'), 'Copiar');
  assert.equal(r.root.getAttribute('aria-label'), 'Configurações');
  assert.ok(r.observed.attributeFilter.includes('title'));
  b.setAttribute('title','Remove');
  b.removeAttribute('aria-label');
  r.flush();
  assert.equal(b.getAttribute('title'), 'Remover');
  assert.equal(b.getAttribute('aria-label'), null);
  assert.equal(r.conversation.nodeValue, 'Close');
  assert.equal(r.protectedButton.getAttribute('title'), 'Open');
  w.freehandLanguage('zh');
  assert.equal(d.documentElement.lang, 'zh-CN');
  assert.equal(r.visible.nodeValue, '新建会话');
  assert.equal(b.getAttribute('title'), '移除');
  w.freehandLanguage('en');
  assert.equal(r.visible.nodeValue, ' New conversation ');
  assert.equal(b.getAttribute('title'), 'Remove');
  w.freehandLanguage('__proto__');
  assert.equal(d.documentElement.lang, 'en');
  assert.deepEqual(r.sent, ['pt-BR','zh','en','en']);
});

test('Brazilian Portuguese covers existing catalog keys and dynamic placeholders', () => {
  const {zh, ptBR, patterns, ptPatterns} = vm.runInNewContext(source.replace('  const locales =',
    '  return {zh, ptBR, patterns, ptPatterns};\n  const locales ='));
  const missing = Object.keys(zh).filter(key => typeof ptBR[key] !== 'string' || !ptBR[key].trim());
  assert.deepEqual(missing, []);
  const captures = text => [...new Set(text.match(/\$[1-9]/g) || [])].sort();
  for (const [pattern, chinese] of patterns) {
    assert.ok(ptPatterns.has(pattern.source), pattern.source);
    assert.deepEqual(captures(ptPatterns.get(pattern.source)), captures(chinese), pattern.source);
  }
  const {window: w} = renderer();
  w.freehandLanguage('pt-BR');
  assert.equal(w.freehandTranslate('New sessions use the Responses API at http://localhost:9876.'),
    'Novas sessões usam a API Responses em http://localhost:9876.');
  assert.equal(w.freehandTranslate('“Ler README.md” is done'), '“Ler README.md” terminou');
  assert.equal(w.freehandTranslate('Add to favorites (Ctrl+Shift+B)'), 'Adicionar aos favoritos (Ctrl+Shift+B)');
  assert.equal(w.freehandTranslate('Reconnecting 2/5'), 'Reconectando (2/5)');
  assert.equal(w.freehandTranslate('HTTP 418 from provider: original diagnostic'),
    'HTTP 418 from provider: original diagnostic');
  assert.equal(w.freehandTranslate('constructor'), 'constructor');
});

test('native menus keep Electron roles and actions, and update dialogs keep indices and dynamic versions', () => {
  const click = () => {};
  const template = {items:[{label:'File', submenu:{items:[{label:'New Session', click, accelerator:'CmdOrCtrl+N'},
    {label:'Quit', role:'quit'}]}}, {label:'Window', role:'windowMenu', submenu:{items:[{role:'minimize'}]}},
    {label:'About Freehand', role:'about'}]};
  assert.equal(native.localizeMenu('en', template, 'Freehand'), template);
  assert.equal(template.items[0].label, 'File');
  native.localizeMenu('pt-BR', template, 'Freehand Community');
  assert.equal(template.items[0].label, 'Arquivo');
  assert.deepEqual(template.items[0].submenu.items[0], {label:'Nova sessão', click, accelerator:'CmdOrCtrl+N'});
  assert.deepEqual(template.items[0].submenu.items[1], {label:'Sair', role:'quit'});
  assert.equal(template.items[1].submenu.items[0].label, 'Minimizar');
  assert.equal(template.items[2].label, 'Sobre Freehand Community');
  const dialog = { type:'info', message:'Freehand 0.6.0-beta.2 is ready', cancelId:1, defaultId:0,
    detail:'Finish running tasks and close integrated terminals before installing. Close Freehand conversations in T3 as well.',
    buttons:['Restart and install','Later'] };
  const pt = native.localizeDialog('pt-BR', dialog);
  assert.equal(pt.message, 'Freehand 0.6.0-beta.2 está pronto para instalar');
  assert.deepEqual(pt.buttons, ['Reiniciar e instalar','Mais tarde']);
  assert.equal(pt.cancelId, 1);
  assert.equal(pt.defaultId, 0);
  assert.match(pt.detail, /Feche também as conversas do Freehand no T3/);
  assert.equal(dialog.buttons[1], 'Later');
  assert.equal(native.translate('pt-BR', "You're up to date on the preview channel."),
    'Seu Freehand está atualizado no canal de prévia.');
  assert.equal(native.preference('pt-BR'), 'pt-BR');
  assert.equal(native.preference('pt-PT'), null);
  assert.equal(native.preference({language:'pt-BR'}), null);
  assert.equal(native.translate('pt-BR', 'ENOENT: D:/fake folder/freehand.exe'),
    'ENOENT: D:/fake folder/freehand.exe');
});
