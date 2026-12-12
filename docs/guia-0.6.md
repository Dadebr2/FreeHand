# Freehand Community 0.6 para Windows

A [prévia para Windows x64](https://github.com/Dadebr2/FreeHand/releases/tag/v0.6.0) inclui Electron,
o serviço local e o adaptador ACP do T3. Funciona com PowerShell sem instalar o WSL.
O instalador se chama `Freehand-Setup-0.6.0.exe`. Compare o SHA-256 com `SHA256SUMS.txt` da mesma versão.

Antes de atualizar, termine os trabalhos em execução. Preserve o perfil e confira o
[guia do T3](t3-migration.md) se o seu adaptador ainda usar uma pasta separada.
O aplicativo e o adaptador podem usar o mesmo perfil. Uma conversa existente conserva sua seleção de modelo.
O registro dos testes de cada entrega está no [histórico de checkpoints](delivery-0.6.md).

## Primeiros passos

1. Em **Configurações → Modelos**, escolha uma conexão. Para o OpenCodex local, inicie o serviço,
   atualize o catálogo e escolha um modelo e um dos níveis de esforço que ele oferece.
2. No desktop, abra **Ações guiadas** no menu da conversa ou digite `/actions`.
   Escolha uma ação, confira a prévia e clique em **Inserir como rascunho**. Revise o texto antes de enviar.
3. No T3, use os comandos diretos em uma mensagem de texto sem anexos.
   Para ver perfis e consumo, use `/model-lab overview` e `/model-lab usage`.

## Um exemplo de trabalho com verificação

Envie cada linha separadamente em uma conversa de teste. A terceira linha inicia uma chamada ao modelo.
Em um projeto confiável, uma meta com acesso a ferramentas pode modificar arquivos.

~~~text
/plan set ["Calcular a soma","Conferir o resultado"]
/goal set {"objective":"Calcule 17 + 25 sem usar ferramentas","criteria":["A soma é 42"]}
/goal run 1
/goal status
~~~

Confira o resultado. Se estiver correto, use `/goal verify 1 Conferi a soma e obtive 42` e
`/plan done 1`. O relatório do modelo não aprova os critérios. Uma verificação registra a evidência informada
por você. Para devolver um critério à lista de pendências, use `/goal reopen 1`.

## Escolha o recurso

| Para fazer isso | Use |
| --- | --- |
| Pedir outra opinião | `/review --independent --model MODELO -- PERGUNTA E EVIDÊNCIAS`. Escolha outro modelo da mesma conexão. Só o texto depois de `--` vai ao revisor. |
| Retomar em outra conversa | Em **Ações guiadas → Passagem manual**, informe o ID de uma conversa do mesmo projeto, o resumo, o estado e as pendências. Copie o comando de recebimento na conversa de destino. |
| Dividir uma tarefa | `/teams` no desktop ou `/swarm --async 2 --review TAREFA`. Acrescente `--tools` para autorizar comandos no projeto confiável. Acompanhe com `/swarm list`. |
| Trabalhar com contexto menor | Verifique `/budget`. Use `/compact` para pedir ao modelo um resumo do histórico. Em `/memories`, selecione recuperação manual se quiser escolher as notas a cada uso. |
| Instalar uma skill | Em `/extensions`, revise o conteúdo e os anexos antes de importar. A importação mantém a invocação explícita por padrão. O instalador não inclui skills ou configurações pessoais. |
| Salvar ou recuperar arquivos | `/checkpoint antes do teste` salva os arquivos. `/rollback ID` mostra uma prévia. A restauração exige uma segunda ação com `--apply`. |
| Consultar uma página pública | `/browser open https://www.iana.org/help/example-domains` lê texto e links. Use `/browser links` para ver os destinos disponíveis. |
| Pesquisar nas fontes escolhidas | `/research Para que servem os domínios de exemplo? -- https://www.iana.org/help/example-domains` envia a pergunta e trechos ao modelo. A conferência das citações verifica a correspondência textual. Avalie se a fonte sustenta a conclusão. |
| Preparar um agendamento | `/automate preview daily 08:30 --tz America/Sao_Paulo -- Sugira uma palavra do dia.` Só a confirmação na mesma conversa e pasta ativa a tarefa. Acompanhe com `/automate status`. |
| Diagnosticar o serviço | `/doctor` consulta o estado local. `/doctor --live` também atualiza o catálogo. |

## Limites desta prévia

- O leitor aceita HTML e texto público por HTTPS. Sites com autenticação, páginas dependentes de JavaScript
  e PDFs ficam fora do leitor. A pesquisa usa até cinco URLs fornecidas e requer Chat Completions ou Responses.
- O agendador depende do serviço local em execução. Mantenha o desktop aberto. As tarefas usam a conexão padrão
  do perfil com autenticação explícita `api_key` ou `none`, sem acesso a arquivos, comandos ou histórico de chat.
- O histórico local, as notas e os agendamentos podem conter dados sensíveis. Revise o que envia a cada provedor.
  A aprendizagem exige adesão e confirmação. O acesso ao histórico do T3 pela central começa desmarcado.
- O painel de extensões aceita pacotes de skills compatíveis. Ele não executa código arbitrário de plugins.
  Servidores MCP configurados no Freehand e servidores encaminhados por clientes ACP têm requisitos diferentes.
- Metas, revisão, pesquisa, compactação e equipes podem gerar cobrança do provedor. Acompanhe o consumo no
  Laboratório de modelos. Os valores dependem dos dados disponíveis em cada conexão.

Consulte os guias de [ações](tasksui.md), [metas e passagem](objectives.md), [equipes](swarm2.md),
[perfis](labui.md), [memória](memplus.md), [extensões](extensions.md), [OAuth](oauth.md),
[agendamentos](schedules.md), [pesquisa](research.md), [restauração](restore.md) e [uso de contexto](context-privacy.md).
