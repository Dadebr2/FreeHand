// Localize Electron-owned text even when the service and renderer cannot start.
const messages = {
  "Windows denied access to the Freehand profile. Ask your administrator to check Modify access for your account, then retry.":
    "O Windows negou acesso ao perfil. Peça ao administrador que confira a permissão Modificar da sua conta nesta pasta e tente novamente.",
  "Settings…": "Configurações…",
  File: "Arquivo",
  "New Session": "Nova sessão",
  "Open Folder…": "Abrir pasta…",
  "Go Anywhere…": "Ir para…",
  Edit: "Editar",
  "Find…": "Buscar…",
  "Find Next": "Buscar próxima ocorrência",
  "Find Previous": "Buscar ocorrência anterior",
  View: "Exibir",
  Files: "Arquivos",
  Terminal: "Terminal",
  Inbox: "Caixa de entrada",
  "Service Health": "Estado do serviço",
  "Toggle Sidebar": "Mostrar ou ocultar a barra lateral",
  Help: "Ajuda",
  "Service Health & Recovery": "Estado e recuperação do serviço",
  "Check for Updates…": "Verificar atualizações…",
  "Freehand recovery": "Recuperação do Freehand",
  "The local service could not start": "Não foi possível iniciar o serviço local",
  "Conversations and credentials were not removed.": "As conversas e as credenciais foram preservadas.",
  "The bundled CLI is missing. Reinstall Freehand, or choose an existing CLI for development.":
    "A CLI incluída no aplicativo está ausente. Reinstale o Freehand ou escolha uma CLI existente "
    + "para desenvolvimento.",
  Retry: "Tentar novamente",
  "Choose CLI…": "Escolher CLI…",
  "Open data folder": "Abrir pasta de dados",
  "Installation help": "Ajuda de instalação",
  Quit: "Sair",
  OK: "OK",
  "Open Folder": "Abrir pasta",
  "Save As": "Salvar como",
  "Choose the freehand executable": "Escolher o executável do Freehand",
  "Development installation": "Instalação para desenvolvimento",
  "Released builds include the CLI. For a source checkout, install it with:":
    "As versões distribuídas já incluem a CLI. Para uma cópia do código-fonte, instale a CLI com:",
  "Updates are available in installed releases, not development builds.":
    "As atualizações estão disponíveis nas versões instaladas do Freehand. Versões de desenvolvimento não as recebem.",
  "Open the official release page and verify the checksum before installing manually.":
    "Abra a página oficial da versão e confira a soma de verificação antes de instalar manualmente.",
  "Download the installer for this computer, then install it manually.":
    "Baixe o instalador para este computador e instale manualmente.",
  "No matching installer was found. Open the release page to review supported platforms.":
    "Nenhum instalador compatível foi encontrado. Consulte as plataformas aceitas na página da versão.",
  "Open installer download": "Abrir download do instalador",
  "Open release page": "Abrir página da versão",
  Later: "Mais tarde",
  "Update postponed.": "Atualização adiada.",
  "Opened the official download. Finish tasks and close Freehand before replacing the app.":
    "O download oficial foi aberto. Conclua as tarefas e feche o Freehand antes de substituir o aplicativo.",
  "Finish running tasks and close integrated terminals before installing.":
    "Conclua as tarefas em execução e feche os terminais integrados antes de instalar.",
  "Close Freehand conversations in T3 as well.": "Feche também as conversas do Freehand no T3.",
  "Restart and install": "Reiniciar e instalar",
  "Update downloaded. Check for updates again when ready to install.":
    "Atualização baixada. Verifique as atualizações novamente quando estiver pronto para instalar.",
  "Close Freehand conversations in T3 before installing.": "Feche as conversas do Freehand no T3 antes de instalar.",
  "Restarting to install the update.": "Reiniciando para instalar a atualização.",
  "Update verification or installation failed. No automatic update was installed.":
    "Falha na verificação ou na instalação. Nenhuma atualização automática foi instalada.",
  "Installation could not start. Your update is kept; check Service Health and try again.":
    "Não foi possível iniciar a instalação. A atualização foi mantida. Confira Estado do serviço e tente novamente.",
  "This Mac build cannot install updates in place: a Developer ID signature is required.":
    "Esta versão para Mac exige uma assinatura Developer ID para instalar atualizações pelo aplicativo.",
  "This package cannot install updates in place.": "Este pacote não instala atualizações pelo aplicativo.",
  "GitHub has not provided a verified installer checksum.": "O GitHub não forneceu uma soma verificada do instalador.",
  "This release is not marked Developer ID signed; automatic installation is disabled.":
    "A versão não está marcada como assinada com Developer ID. A instalação automática está desativada.",
  "This update cannot be installed automatically on this system.":
    "Não é possível instalar esta atualização automaticamente neste sistema.",
  "Download the update? You will be asked again before restarting to install.":
    "Baixar a atualização? Você poderá confirmar antes de reiniciar para instalar.",
  Download: "Baixar",
  "Automatic update failed. Check your connection or use the official installer.":
    "A atualização automática falhou. Verifique sua conexão ou use o instalador oficial.",
  "Update check failed. Check your connection and try again; no update was installed.":
    "Não foi possível verificar atualizações. Verifique sua conexão e tente novamente. Nada foi instalado.",
};
const roles = {
  about: "Sobre {app}", hide: "Ocultar {app}", hideothers: "Ocultar outros", unhide: "Mostrar todos", quit: "Sair",
  services: "Serviços", undo: "Desfazer", redo: "Refazer", cut: "Recortar", copy: "Copiar", paste: "Colar",
  selectall: "Selecionar tudo", reload: "Recarregar", toggledevtools: "Ferramentas de desenvolvedor",
  resetzoom: "Tamanho real", zoomin: "Ampliar", zoomout: "Reduzir", togglefullscreen: "Alternar tela cheia",
  windowmenu: "Janela", minimize: "Minimizar", zoom: "Ajustar tamanho", close: "Fechar", front: "Trazer todas à frente",
  togglewindowtabbar: "Mostrar ou ocultar a barra de abas", selectnexttab: "Selecionar próxima aba",
  selectprevioustab: "Selecionar aba anterior", movetabtonewwindow: "Mover aba para outra janela",
  mergeallwindows: "Combinar todas as janelas",
};

function preference(value) {
  return value === "pt-BR" || value === "zh" || value === "en" ? value : null;
}

function translate(locale, source) {
  if (locale !== "pt-BR" || typeof source !== "string") return source;
  if (Object.hasOwn(messages, source)) return messages[source];
  const release = /^Freehand (\S+) is (available|ready)$/.exec(source);
  if (release) {
    return `Freehand ${release[1]} está ${release[2] === "available" ? "disponível" : "pronto para instalar"}`;
  }
  const channel = /^You're up to date on the (preview|stable) channel\.$/.exec(source);
  if (channel) return `Seu Freehand está atualizado no canal ${channel[1] === "preview" ? "de prévia" : "estável"}.`;
  const taskWarning = "Finish running tasks and close integrated terminals before installing. ";
  if (source.startsWith(taskWarning)) {
    return translate(locale, taskWarning.trimEnd()) + " " + translate(locale, source.slice(taskWarning.length));
  }
  if (source.includes("\n")) return source.split("\n").map((line) => translate(locale, line)).join("\n");
  return source;
}

function localizeMenu(locale, menu, appName) {
  if (locale === "pt-BR") {
    for (const item of menu.items) {
      const role = item.role?.toLowerCase();
      if (role && Object.hasOwn(roles, role)) item.label = roles[role].replace("{app}", () => appName);
      else if (item.label) item.label = translate(locale, item.label);
      if (item.submenu) localizeMenu(locale, item.submenu, appName);
    }
  }
  return menu;
}

function localizeDialog(locale, options) {
  if (locale !== "pt-BR") return options;
  const localized = { ...options, buttons: (options.buttons || ["OK"]).map((s) => translate(locale, s)) };
  for (const key of ["title", "message", "detail"]) {
    if (typeof options[key] === "string") localized[key] = translate(locale, options[key]);
  }
  return localized;
}

module.exports = { preference, translate, localizeMenu, localizeDialog };
