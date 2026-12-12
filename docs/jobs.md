# Background commands and follow-up messages

Open a conversation and try these commands.

~~~text
/jobs start echo jobs-ready
/jobs status
/jobs status <id>
/jobs output <id>
/jobs cancel <id>
~~~

`/jobs` without arguments lists the session's jobs. A start returns an ID immediately; it can still be waiting for a
pre-command hook. `output` shows the tail of combined stdout/stderr even while running. `cancel` requests a hard stop;
check `status` for completion. A job runs as the FreeHand host user in that conversation's working directory and can
change files while the model is working. Job changes are outside turn snapshots and are not
rolled back by a turn rewind. A session keeps up to 4 active jobs and 32 records, with a 64 KiB output tail per job.
Closing or restarting the owning service loses its job records. None of this output is shared with the model, saved to
the FreeHand transcript, or exported. Do not put sensitive values in command text or output.

The browser keeps the existing distinction: Enter while busy sends for the next model step (or steers); Mod+Enter queues
a separate turn. The outbox's **take back** returns the chosen message and attachments to its draft. A failed send
restores the draft in the originating conversation and preserves newer edits. This uses the existing HTTP/SSE protocol.
It does not add an interrupt-and-send action or change the server's order or retry behavior.

## T3

The bundled Windows launcher admits local background commands. A generic ACP service must explicitly enable
FREEHAND_ACP_JOBS=1 in its launch environment. Project instructions and messages cannot enable this option.
Use a single text block while the conversation is idle. The adapter returns job output as a literal code block.
