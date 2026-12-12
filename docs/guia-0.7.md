# Freehand 0.7 para Windows

A conversa padrão continua com o prompt da Microsoft e uma ferramenta de terminal. No Windows, a ferramenta
`bash` usa PowerShell. O modelo escolhe a estratégia, o tempo de execução e como editar o próprio contexto.
`/swarm`, `/plan`, `/review` e `/research` continuam disponíveis sob demanda.

## Memória e contexto

- A recuperação de notas é manual por padrão. Use `/memory termo` para procurar uma nota e copie apenas
  o que desejar para a mensagem. A consulta local não envia a nota ao modelo.
- Na Central de Memória, o modo automático permite incluir notas relevantes na primeira mensagem de novas
  conversas. Os modos automático e desligado já salvos são respeitados. O aprendizado continua opcional.
- As skills importadas pelo Centro de Skills ficam disponíveis por comando. Skills próprias ou de projetos
  confiáveis seguem o comportamento da Microsoft e podem ser anunciadas se permitirem invocação pelo modelo.
- A compactação automática permanece desabilitada por padrão. A opção salva no perfil prevalece.
  Ajuste em Configurações → Contexto para as próximas conversas. A recuperação de estouro de contexto permanece.
  As sessões existentes guardam suas próprias opções.

## Verificação antes da publicação

O fluxo **Freehand core parity** verifica PRs para `windows-native`, inclusive a prévia da mesclagem diária
quando há novidades. A compilação do instalador depende da aprovação dessas verificações.

1. O Git identifica o ancestral comum com a `main` que acompanha a Microsoft. Os arquivos de prompt,
   progresso e compactação devem coincidir. A verificação estrutural cobre o agente e a montagem do contexto
   inicial. Adaptações já revisadas são aceitas apenas para o par de definições original e Windows da 0.6.1.
2. No Linux, as mesmas tarefas são executadas sobre o código da Microsoft e o do fork. Uma API local simulada
   pede uma gravação, lê o resultado e recebe outra mensagem. A verificação compara instruções, ferramentas e
   entrada da primeira requisição nos modos interativo e desktop. O ambiente de teste é fixo e o caminho de
   transcrição é normalizado. O relatório mostra bytes de JSON, sem estimar tokens ou gastos de um modelo real.
3. No Windows, as tarefas rodam novamente usando o PowerShell. A suíte também cobre memória manual, automática
   e desligada, e o instalador é testado em uma máquina descartável.

Para investigar divergências, execute `python .github/scripts/core_guard.py <SHA-da-base>` num clone com
histórico completo e examine o diff da definição apontada. Preserve o núcleo original quando possível.
Uma nova exceção exige justificar a adaptação e incluir um teste de comportamento antes de revisar as referências.
Os testes cobrem cenários determinísticos e não reproduzem os benchmarks do artigo da Microsoft.
