# Freehand Community 0.8 · Windows

## Coordenar conversas

1. Em **Grupos** ou `/groups`, crie um grupo com um objetivo. Adicione sessões pelo painel, pelo menu de uma conversa ou arrastando a conversa até o nome do grupo. **Nova sessão** usa a pasta selecionada.
2. Escolha uma sessão principal para a consolidação. Em **Tarefa**, descreva a responsabilidade de cada sessão e escolha, se necessário, de qual outra sessão ela depende. O painel recusa ciclos. Os estados são manuais. A dependência orienta a preparação da tarefa no painel e não impede o uso normal da conversa.
3. Para repassar um resultado, escolha **Publicar entrega** na origem e selecione uma sessão do mesmo projeto. Marque na última resposta o trecho a repassar. Sem seleção, a resposta inteira será usada, até 12 mil caracteres. Publicar é uma operação local. A referência fica no grupo e não envia mensagem.
4. Na área de entregas, marque as que interessam e escolha **Consolidar selecionadas** na principal ou **Revisar selecionadas** em outra sessão. Confira os trechos e escolha **Inserir no rascunho**. O texto é acrescentado ao rascunho junto com a origem e a data. Revise antes de enviar. Se a resposta de origem tiver mudado, publique a nova entrega.
5. **Ações do grupo** permite renomear, fixar, desafixar, arquivar ou reabrir sessões em lote. Confira a lista antes de confirmar. Sessões ocupadas ficam de fora. Desagrupar elimina a organização, as tarefas e as referências do grupo, preservando as conversas.

Um grupo não executa agentes em segundo plano. Cada sessão conserva seu histórico e suas escolhas. Conversas sem projeto ou em projetos diferentes podem ser organizadas no mesmo grupo, mas não trocam entregas pelo painel.

## Personalizar

Abra **Aparência** ou `/appearance`. Escolha o âmbito geral ou o projeto atual. Ajuste tema, destaque, contraste e fundo. Imagens locais são reduzidas para armazenamento no perfil visual. Restaurar o projeto e salvar volta a aplicar a aparência geral. No menu de uma pasta, **Nome e cor** muda a identificação exibida e permite pesquisar pelo apelido sem mover o diretório.

Use `/plan rename 2 Revisar o resultado` para atualizar o texto de uma etapa do plano. Para mudar o título de uma conversa, use o menu da conversa.

## Interpretar os tempos

Abra **Desempenho** ou `/performance`. Os eventos recebidos no desktop fornecem uma estimativa dos intervalos do turno. Uma interrupção do fluxo limita o que pode ser medido. O registro de chamadas ao modelo aparece separado e pode incluir outros clientes. Um sinal de ponto de restauração não mede toda a duração da preparação. O JSON exportado contém tempos e estados, sem identificadores ou conteúdo das conversas.

No adaptador ACP, a consulta ao catálogo dinâmico pode ocorrer durante a preparação da sessão. O adaptador continua respeitando listas de modelos salvas. A duração de uma conversa completa também inclui a inicialização do cliente, a preparação do projeto, as ferramentas e o provedor.
