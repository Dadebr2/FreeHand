# Swarm orchestration

Swarm analyzes a goal in parallel. A planner divides it into distinct tasks, independent FreeHand model requests
work on those tasks concurrently, and a final request synthesizes their reports. Each worker receives the original
goal, the caller's selected text, and its own assignment. Only the synthesizer sees the other reports. This is an
explicit user action; there is no model tool for starting a swarm.

## Controller contract

Create one `SwarmManager` per controller (from `freehand.swarm`). ## Desktop and ACP commands

- `/swarm [2-4] goal` runs a planner, two to four concurrent workers (three by default), and a synthesizer.
  The current session waits for the result. Use Stop or ACP `session/cancel` to interrupt the run.
- `/swarm status` reads the latest finished run in this session, including each worker's report.
  Reopening the conversation preserves the last snapshot under `.state/swarm.json`.

The controller supplies up to 6,000 characters from the last six user and assistant messages. It applies a
300-second timeout and retains the final answer in the conversation. The model service receives the goal,
the bounded context and the generated work products. Do not include secrets in the task.

The design takes inspiration from the [Antigravity agent manager](https://developers.googleblog.com/build-with-google-antigravity-our-new-agentic-development-platform/).
Workers analyze supplied text. They do not edit files or run commands.

Snapshots have `id`, `state`, `workers`, `result`, and `error`. Worker records have integer `id`, `task`,
`state`, `result`, and `error`. Results and errors are strings or `None`. The top-level active states are
`planning`, `running`, `synthesizing`, and `cancelling`; terminal states are `completed`, `partial`, `failed`,
`cancelled`, and `timed_out`. Worker states are `pending`, `running`, `completed`, `failed`, `cancelled`,
and `timed_out`. A `partial` run has a synthesized result and at least one failed worker. If synthesis fails,
the run is `failed` and the individual reports remain available. A cancelled or timed-out run has no synthesized
result. Render all plan and report text as untrusted model output.

## Boundaries

There is one active run per manager and at most eight retained snapshots. A run makes at most six model requests:
one planner, up to four workers, and one synthesizer, with no orchestration retries. The prompt and explicit context
are limited to 24,000 characters combined. Each accepted response is limited to 8,000 characters; providers that
accept a token limit receive at most 4,096 output tokens (or the active configuration's lower limit). This is a
request and application limit, not a guarantee about provider billing or when a remote server stops computation.

The swarm uses the current FreeHand provider, endpoint, deployment, credentials, model, and reasoning effort.
Arbitrary `request_extra` fields are omitted so they cannot re-enable tools or override the request limits.
No stage can call tools, execute commands, or read or modify the workspace. The `cwd` argument identifies the
caller workspace for the API but is not read or sent to the model. Workers receive only the supplied context, without attachments. Native provider sign-in behavior still applies.
Cancellation interrupts active native requests where supported. Status remains `cancelling` until local cleanup has
finished, so a second swarm cannot overlap a request whose transport has not yet returned.

The Manager concept was inspired by [Google Antigravity's asynchronous agent orchestration](https://developers.googleblog.com/build-with-google-antigravity-our-new-agentic-development-platform/).
