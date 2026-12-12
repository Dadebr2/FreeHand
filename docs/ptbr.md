# Português (Brasil) no Freehand Desktop

Em **Configurações → Aparência → Idioma**, escolha **Português (Brasil)**. A opção usa `pt-BR` no HTML, na
preferência de aparência e no Electron. O seletor mantém o inglês e o chinês simplificado. Na primeira execução sem
preferência salva, o Desktop usa português quando o sistema informa `pt-BR`, ou inglês nos demais casos. A escolha
explícita tem prioridade.

O catálogo em `src/freehand/web/i18n.js` cobre as chaves upstream, os painéis Community, avisos e rótulos
acessíveis. Os padrões preservam referências a arquivos, versões, teclas e valores interpolados. O catálogo em
`desktop/localization.js` serve ao processo principal, inclusive quando o serviço local não consegue iniciar. O
Electron guarda a opção de idioma no estado do aplicativo para usá-la antes que a interface carregue.

Conversas, comandos, diagnósticos brutos, nomes reais de arquivos, títulos de sessões e conteúdo de habilidades
ficam no idioma original. Os controles de seleção de arquivos desenhados pelo sistema seguem o idioma do sistema; os
títulos fornecidos pelo Freehand seguem a preferência do app. O erro que acompanha o diálogo de recuperação pode vir
do serviço ou do sistema. A tradução não muda o canal de atualização, o provedor ou a configuração do T3.
