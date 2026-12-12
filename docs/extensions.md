# Freehand Extensions / Extensões do Freehand

## English

Open **Extensions** (or type `/extensions` in the Freehand web chat). Select a private skill or choose **New
skill**. Keep the `name` and `description` fields at the top of `SKILL.md` and write the instructions below the
second `---`. Choose **Review impact**, then **Save reviewed skill**. A new skill runs only when you invoke it as
`/name`. Its name cannot collide with an existing private skill or slash command. Project skills and commands can
still take precedence in trusted projects.

Leave **Let the model discover this skill automatically** off unless you want its name and description to appear in
the initial context. The preview estimates both the skill file if read and the entry in initial context. It uses
four UTF-8 bytes per token as a rough estimate and excludes shared headers, attachments, and model or provider
overhead. It does not call a model or change context that a session has already loaded.

To import, enter the absolute path to a local Codex plugin bundle (for an installed plugin, choose its version
directory) or to that bundle’s `.codex-plugin/plugin.json`. Choose **List skills in this bundle**, select one skill,
choose its private name, and click **Review import**. Review the displayed Markdown. To copy an attachment, click
**View file**, read its text, and select **Include this attachment** for that file. Click **Review import** again
if you changed the selection, then choose **Install reviewed skill**.
A bundle may declare a relative `skills` directory; the default is `skills/`.
Choose bundles you trust: skill instructions are sent to the model when invoked, and may ask it to use tools.

Only `SKILL.md` and selected UTF-8 `.md`, `.txt`, `.csv` and `.tsv` files under `references/` or `assets/` are
copied. Only the skill is selected by default. Freehand preserves each selected attachment's bytes and relative
path, and rewrites the skill header so the skill is available through its slash command by default.
Executables, scripts, hooks, settings, credential files, MCP configuration, links and other plugin features are not
installed. A skill that depends on an omitted feature may need adaptation. The source bundle is only read, and there
is no automatic scanning, activation, or sync.

To update an import, choose the original or a newer local bundle with the same plugin and skill directory, select
**Sync an existing import**, enter the private name used when installing, and review the new preview. Sync updates
only the skill and any attachments you explicitly review and select. It keeps existing attachments that are
unchecked or missing from the source. If you edited, added, or removed any local file, sync stops and keeps your
files. You can import the newer version under a different name to compare or merge changes yourself. After a sync
that changes files, the panel shows the ID of the previous copy in `extensions-recovery` in your Freehand profile.
These copies do not appear in the skill list. To restore, close Freehand, move the current skill aside, and
move the saved skill directory back under `skills/`.

On ACP, use `/extensions list`, `/extensions impact name`, or `/extensions inspect <bundle path>` locally. The
graphical editor is available in Freehand web. For other ACP automation, `/extensions` also accepts a JSON request
using the same actions and preview checks.

## Português (Brasil)

Abra **Extensões** (ou digite `/extensions` no chat web do Freehand). Selecione uma skill privada ou escolha **Nova
skill**. Mantenha `name` e `description` no início do `SKILL.md` e escreva as instruções abaixo do segundo `---`.
Clique em **Revisar impacto** e depois em **Salvar skill revisada**. Por padrão, a nova skill só é usada quando você
digita `/nome`. Skills e comandos de projetos confiáveis ainda podem ter precedência.

Marque **Permitir que o modelo descubra esta skill automaticamente** somente se quiser listar o nome e a descrição
no contexto inicial. A prévia estima os tokens do arquivo quando lido e da entrada no contexto inicial. Ela aproxima
um token a cada quatro bytes UTF-8 e não inclui cabeçalhos compartilhados, anexos nem custos extras do provedor. A
prévia não consulta o modelo e não altera o contexto já carregado de uma sessão.

Para importar, informe o caminho absoluto do pacote local do Codex (para um plugin instalado, use a pasta da versão)
ou do seu `.codex-plugin/plugin.json`. Selecione **Listar skills deste pacote**, escolha uma skill e um nome
privado e clique em **Revisar importação**. Leia o Markdown exibido. Para copiar um anexo, clique em **Ver arquivo**,
leia o texto e marque **Incluir este anexo** para aquele arquivo. Se mudar a seleção, clique novamente em
**Revisar importação** e depois em **Instalar skill revisada**. O manifesto pode indicar uma pasta relativa de
skills; o padrão é `skills/`. Use pacotes de confiança: ao
invocar a skill, ela pode orientar o modelo a usar ferramentas.

Por padrão, só o `SKILL.md` é selecionado. Você pode incluir arquivos nos formatos
`.md`, `.txt`, `.csv` e `.tsv` em UTF-8 nas pastas `references/` ou
`assets/`. Os bytes e os caminhos relativos desses anexos são mantidos. A skill importada fica disponível por comando de
barra por padrão. Scripts, executáveis, hooks, configurações, credenciais, links e outros recursos do plugin não
são instalados. Se a skill depender de algum deles, talvez
precise de adaptação. O pacote de origem é apenas lido. A importação e a sincronização sempre exigem sua
confirmação.

Para atualizar, selecione o pacote original ou uma versão mais nova com o mesmo plugin e a mesma pasta da skill,
escolha **Sincronizar uma importação existente** e informe o nome privado usado na instalação. Revise a prévia antes
de sincronizar. Só a skill e os anexos que você revisar e marcar serão atualizados. Anexos locais desmarcados ou
ausentes da origem são preservados. Se algum arquivo local tiver sido editado, adicionado ou removido, a sincronização
para e preserva os arquivos. Você pode importar com outro nome para comparar as versões. Quando a sincronização
altera arquivos, a interface mostra o ID da cópia anterior na pasta `extensions-recovery` do perfil do Freehand. Para
restaurar, feche o Freehand, mova a skill atual para outro local e mova a pasta da cópia de volta para `skills/`.
Essas cópias não aparecem na lista de skills.

No ACP, use `/extensions list`, `/extensions impact nome` ou `/extensions inspect <caminho do pacote>`. O editor
visual fica no Freehand web. Para automação em ACP, `/extensions` também aceita uma solicitação em JSON com as
mesmas ações e verificações de prévia.
