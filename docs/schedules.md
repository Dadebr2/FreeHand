# Scheduled model tasks

Use `/automate` to run a prompt once or on a regular schedule while the FreeHand Desktop service is running. A task
starts only after you confirm its preview. Each run starts a fresh model request and saves the reply in schedule
history. It does not reply in the conversation that created it. These are local settings for the current FreeHand
profile, so a Desktop and ACP client using the same profile see the same schedules.

Choose a trusted project and a supported model connection in your profile. The preview shows the exact prompt,
project, destination host, model, authentication, next run, delay policy, and tools. A preview never contacts the
model or shows a credential. Confirm with the displayed command from the same session and project folder, within
ten minutes and before the first listed occurrence. API key requests may be billed to that account. Preview and
confirm a new task if the effective connection, deployed model, credentials, or project trust change.

```text
/automate preview once 2030-01-07T09:00Z -- Suggest three titles for a fictional short story.
/automate preview every 6h -- Give me one new example of a cooperative game.
/automate preview daily 08:30 --tz America/Sao_Paulo -- Write one Portuguese vocabulary exercise.
/automate preview weekly mon 09:30 --tz +05:30 --missed latest --tool scheduled_time -- Write a date-based riddle.
/automate confirm TOKEN
/automate status
/automate status ID
/automate history ID
/automate pause ID
/automate resume ID
/automate cancel ID
```

Use `--` to separate options from the literal prompt. Intervals run from the first time shown in the preview and can
range from five minutes to 31 days. Daily and weekly schedules use wall time in the named zone. A time skipped during a
clock change has no occurrence; a repeated time occurs only at the first instant. For a one-off task, give an ISO
8601 timestamp with an offset, or a local time and `--tz`. Use an explicit offset if the local time is ambiguous.
UTC and fixed offsets work without extra time zone data. Named IANA zones on Windows require the `tzdata` package if
there is no system IANA database.

The default `--missed skip` runs only the latest occurrence if it was due in the last 90 seconds. `--missed latest`
extends that window to one hour. On recovery the service discards older occurrences as a group. Resuming a paused
schedule drops its backlog even with `latest`. A cancelled task has no future runs. An occurrence already claimed can
finish; a crash after claim leaves its result unknown and FreeHand does not resend it. Keep the Desktop service
running while you need schedules to run. If the service closes or the machine is asleep, it cannot start tasks.

Tasks use the model connection configured in the FreeHand profile. Supported connections are OpenAI Responses,
Chat Completions, and Anthropic Messages. The effective connection must select `api_key` explicitly, or `none`
for an endpoint that allows unauthenticated requests. The runner refuses `auto` and does not fall back from
sign-in or a missing API key. ChatGPT sign-in, Google OAuth, GitHub Copilot, and custom request fields are not
supported. The endpoint must support bounded, non-streaming requests over HTTPS or HTTP loopback. The runner
ignores environment proxy and certificate overrides. Tools are disabled by default.
The only tool you can authorize is `scheduled_time`, which returns the occurrence's approved date and time.
The runner allows one such tool call and at most two model requests per occurrence. It does not open project files,
load project instructions, run shell commands, expand slash commands, or send notifications elsewhere.

FreeHand keeps up to 20 history entries per task and shows the 10 most recent for the selected scope. Model replies
stored in history are limited to 4,000 characters. The profile also keeps the exact prompt you approved. Use the same
care as with a normal model prompt; anyone with access to your FreeHand profile can read that data.

## Desktop and ACP

Send a single direct text message in an idle session without attachments or queuing. The bundled T3 launcher
supports schedule commands. Other local, operator-controlled ACP hosts can set `FREEHAND_ACP_SCHEDULES=1`
to opt in. Set it to `0` to disable schedule management in the bundled adapter. ACP never polls for due tasks.

The local web service checks for scheduled work every five seconds. A run in progress holds the service busy.
Closing the last window can allow the service to exit when idle. Keep Desktop open to run scheduled tasks.
The service uses the same effective profile as the command handler and claims each task before contacting the
model. Keep this profile on a filesystem with cross-process locks and durable atomic replacement. Restoring
an old schedule file can reintroduce occurrences already consumed.
