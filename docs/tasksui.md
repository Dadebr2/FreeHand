# Desktop guided actions / Ações guiadas

Open **Guided actions** from the slash menu with `/actions`. Select a module and an action, fill the fields, and check
the literal command preview. **Insert as draft** puts it in the composer. Review the text there, then send it yourself
to run the command. **Use example** fills only the example fields and does not submit anything.

Abra **Ações guiadas** no menu de comandos com `/actions`. Selecione o módulo e a ação, preencha os campos e confira
o comando na prévia. **Inserir como rascunho** põe o texto no campo de mensagem. Revise e envie você mesmo para
executar o comando. **Usar exemplo** preenche apenas os campos do exemplo e não envia nada.

Examples / Exemplos:

- Plan / Plano: `/plan set ["Reproduce the failure","Run the tests"]`
- Goal / Meta: `/goal set {"objective":"Reject empty input","criteria":["The parser reports an error"]}`
- Independent review / Revisão independente:
  `/review --independent --model REVIEWER_ID -- Scope: parser. Evidence: paste the actual excerpt here.`
- Manual handoff / Passagem manual:
  `/handoff send TARGET_SESSION_ID {"summary":"Ready","status":"Tests passed","tasks":["Review the fix"]}`
- Schedules / Agendamentos:
  `/automate preview daily 08:30 --tz America/Sao_Paulo -- Write a vocabulary exercise.`
- Browser / Navegador: `/browser open https://www.iana.org/help/example-domains`
- Research / Pesquisa: `/research What are example domains for? -- https://www.iana.org/help/example-domains`

Replace `REVIEWER_ID` with a different model from the same connection, and use actual scope and evidence suitable for
that provider. For handoff, use another session in the same project and the exact IDs. The dialog shows the current
session ID; the send receipt supplies both values for **Receive a handoff** in the destination. For schedules, send the
preview, check the host's reply, then enter the confirmation command yourself. Browser and research accept public HTTPS
sources; the server decides whether it can access them. See [objectives](objectives.md), [schedules](schedules.md), and
[research](research.md) for details.

## Starting from a draft

If you already have unsent text or an attachment, the panel will not replace it. A session change closes the panel.
Backend checks apply when you send the command. Schedule confirmation is always manual.

Se você já tiver um rascunho ou um anexo, o painel preserva ambos. Trocar de conversa fecha o painel.
O serviço valida os dados ao enviar. A confirmação de um agendamento é sempre manual.
