# Freehand Community para Windows

A interface Electron e o adaptador ACP do T3 usam o executável distribuído junto com o aplicativo.
O perfil padrão fica em `~/.freehand`. Se já houver uma pasta do T3, confira o
[guia de migração](t3-migration.md) antes de mudar o comando. A migração não mescla pastas separadas.

Veja o [guia da versão 0.6](guia-0.6.md) para usar ações guiadas, perfis, metas, pesquisa e agendamentos.

## Como usar

1. Em Settings, abra as conexões e selecione o OpenCodex local ou configure o seu serviço.
   O seletor consulta `/models`, guarda a última resposta válida por conexão e indica o uso de cache no desktop.
2. No seletor de modelo, escolha o esforço entre os níveis anunciados pelo serviço. O T3 recebe o mesmo
   catálogo por ACP. Clientes ACP podem escolher o modelo e o esforço com `session/set_config_option`.
3. Use `/skills` no desktop e escolha **Scan Codex**. Ative uma skill, depois use `/nome` em uma das interfaces.
   A descoberta requer a CLI do Codex no PATH ou `FREEHAND_CODEX_EXE`. As importações são explícitas.
   **Sync** atualiza uma cópia gerenciada. Uma cópia preexistente ou editada à mão fica protegida.
4. Clique no indicador de contexto para ver os tokens da última chamada e o limite da janela do modelo.
5. Abra **Usage dashboard** ou `/dashboard` para ver uso, custo estimado, velocidade e cache.
   A ausência de preços ou de dados completos pode limitar as estimativas. Consulte `/insights` no T3.
6. Abra **Context edits** para comparar itens incluídos e removidos do contexto. Em ACP, use
   `/insights` para listar as edições e `/insights 1` para detalhar a primeira. É preciso haver registros da sessão.
7. Com a conversa ociosa, selecione um modelo de outra conexão. A mudança em uma sessão existente preserva
   o histórico e os padrões gerais. Clientes ACP que exibem opções personalizadas podem usar **Connection**.
   O próximo pedido envia o contexto ao novo serviço. Confira o destino antes de enviar dados privados.
8. A [atualização](windows-release.md) usa o canal de pré-lançamentos do fork. A instalação depende de confirmação
   e atualiza também o adaptador. Feche as sessões ACP ativas antes de aplicar a nova versão.

## Memória e orquestração

Use `/remember texto` para salvar uma nota da pasta ou `/remember --global texto` para todas as pastas.
Consulte `/memory`, pesquise com `/memory termo` e remova com `/forget 3`. As notas ficam em
`memory.sqlite3` no perfil, sem criptografia adicional. O primeiro pedido de uma nova conversa pode enviar
até cinco notas ao provedor, com limite de 1.800 caracteres no conjunto. Evite segredos. Apagar uma nota
não apaga o conteúdo já incluído em conversas anteriores.

No desktop ou T3, use [`/swarm 2 confira os testes e revise a documentação`](swarm.md).
Os executores usam as ferramentas disponíveis na sessão, na mesma pasta e com as mesmas restrições.
Eles podem modificar arquivos e executar comandos. Para uma revisão, peça explicitamente que não alterem arquivos.
Use `/swarm status` para consultar os resultados. Interromper a execução não desfaz alterações já feitas.
A execução envolve várias chamadas ao provedor selecionado, com consumo adicional de tokens.

## Referências de implementação

O fork adapta ideias dos PRs do projeto da Microsoft aos processos nativos do Windows.
Os links identificam a origem de cada frente e não indicam integração integral ou aprovação da Microsoft.

- Catálogo, conexão e ACP — [#249](https://github.com/microsoft/FreeHand/pull/249),
  [#351](https://github.com/microsoft/FreeHand/pull/351), [#363](https://github.com/microsoft/FreeHand/pull/363)
  e [#543](https://github.com/microsoft/FreeHand/pull/543).
- Skills — [#200](https://github.com/microsoft/FreeHand/pull/200).
- Contexto e métricas — [#241](https://github.com/microsoft/FreeHand/pull/241),
  [#309](https://github.com/microsoft/FreeHand/pull/309), [#377](https://github.com/microsoft/FreeHand/pull/377)
  e [#504](https://github.com/microsoft/FreeHand/pull/504).
- Distribuição — [#107](https://github.com/microsoft/FreeHand/pull/107) e
  [#201](https://github.com/microsoft/FreeHand/pull/201).
