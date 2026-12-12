const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const test = require('node:test');
const integration = process.cwd();
const read = (file, where = process.cwd()) => fs.readFileSync(path.join(where,file), 'utf8');

test('the appearance selector offers and saves pt-BR using the integrated renderer', () => {
  const catalog = read('src/freehand/web/i18n.js');
  const renderer = read('src/freehand/web/workbench.js', integration);
  const window = {}, document = { body: {}, documentElement: { lang: 'en' }, querySelectorAll: () => [] };
  const el = (tag, _, text) => ({tag, text, children: [], handlers: {},
    append(child) { this.children.push(child); }, addEventListener(event, fn) { this.handlers[event] = fn; } });
  const saved = [], rendered = [], prefs = { language: 'en' };
  const ctx = {window, document, el, prefs, open: page => rendered.push(page),
    change: (key, value) => { prefs[key] = value; saved.push(value); window.freehandLanguage(value); },
    MutationObserver: class { observe() {} }};
  vm.runInNewContext(catalog, ctx);
  const select = renderer.match(/  const select = \(options, value, change\) => \{[^]+?\n  \};/)[0];
  const option = renderer.slice(renderer.indexOf('      const languages = window.freehandLanguages'),
    renderer.indexOf('      font.setAttribute("aria-label", "Font")'));
  const control = vm.runInNewContext(select + '\n' + option + '\nlanguage;', ctx);
  assert.deepEqual(Array.from(control.children, option => [option.value, option.text]),
    [['en','English'], ['zh','简体中文'], ['pt-BR','Português (Brasil)']]);
  for (const [value, lang] of [['pt-BR','pt-BR'], ['zh','zh-CN'], ['en','en']]) {
    control.value = value;
    control.handlers.change();
    assert.equal(prefs.language, value);
    assert.equal(document.documentElement.lang, lang);
  }
  assert.deepEqual(saved, ['pt-BR','zh','en']);
  assert.deepEqual(rendered, ['appearance','appearance','appearance']);
});

test('the preload sends the locale and the main process accepts it only from the current trusted renderer', () => {
  let bridge, menu, writes = 0, saved = {};
  const sent = [], handlers = new Map();
  const preload = { contextBridge: { exposeInMainWorld(_, value) { bridge = value; } },
    ipcRenderer: { send: (...args) => sent.push(args) } };
  vm.runInNewContext(read('desktop/preload.js', integration), { require: () => preload, process: { platform:'win32' } });
  bridge.setLanguage('pt-BR');
  assert.deepEqual(sent, [['set-language','pt-BR']]);
  const electron = { app: { name:'Freehand', getPath: () => 'fake-profile', getLocale: () => 'en-US',
    requestSingleInstanceLock: () => false, quit() {} },
    ipcMain: { handle() {}, on: (name, fn) => handlers.set(name, fn) },
    Menu: { buildFromTemplate(items) { return {items: items.map(item => ({...item,
      submenu: item.submenu && this.buildFromTemplate(item.submenu)}))}; }, setApplicationMenu(value) { menu = value; } } };
  const local = require(path.resolve('desktop/localization.js'));
  const mock = { electron, './localization': local, './recovery': {}, './package.json': {},
    './notice': {createNotices: () => ({})}, 'node:os': {}, 'node:path': path, 'node:child_process': {},
    'node:fs': { readFileSync: () => JSON.stringify(saved), mkdirSync() {},
      writeFileSync(_, json) { writes++; saved = JSON.parse(json); } } };
  const context = {require: name => { assert.ok(Object.hasOwn(mock,name), name); return mock[name]; },
    URL, process: {platform:'win32', env:{}}, __dirname:'fake-app', sender: {} };
  vm.runInNewContext(read('desktop/main.js') + '\nwin = {webContents: sender}; allowedOrigin = "http://127.0.0.1:4567";',
    context);
  const handler = handlers.get(sent[0][0]), origin = 'http://127.0.0.1:4567';
  handler({sender: context.sender, senderFrame:{url:'http://example.invalid'}}, 'pt-BR');
  handler({sender: {}, senderFrame:{url:origin}}, 'pt-BR');
  handler({sender: context.sender, senderFrame:{url:origin}}, 'pt-PT');
  assert.equal(writes, 0);
  const trusted = {sender: context.sender, senderFrame:{url:origin}};
  handler(trusted, sent[0][1]);
  assert.equal(saved.language,'pt-BR');
  assert.equal(menu.items.find(item => item.label === 'Arquivo')?.submenu.items[0].label, 'Nova sessão');
  handler(trusted,'pt-BR');
  assert.equal(writes, 1);
  handler(trusted,'en');
  assert.equal(saved.language,'en');
  assert.equal(menu.items.find(item => item.label === 'File')?.submenu.items[0].label, 'New Session');
});

test('the native module is packaged and notification cards have pt-BR wording', () => {
  const payload = JSON.parse(read('desktop/package.json', integration));
  assert.ok(payload.build.files.includes('localization.js'));
  const html = read('desktop/notice.html', integration);
  const setup = html.match(/const WORDS = \{[^]+?\n\};/)[0];
  const pick = html.match(/  const lang = String\(note.lang[^]+?\n  const words = [^\n]+;/)[0];
  for (const [lang, expected] of [['pt-BR','Resposta pronta'],['zh-CN','回复已完成'],['en','Reply is ready']]) {
    assert.equal(vm.runInNewContext(setup + '\n' + pick + '\nwords.done', {note:{lang}}), expected);
  }
});
