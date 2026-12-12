# Swarm orchestration

Use `/swarm 2 check the tests and review the documentation` in Desktop or ACP.
The planner splits the goal into independent assignments. Workers share the session workspace and use
its available tools. The planner and the final synthesizer cannot call tools. Starting a swarm requires
an explicit user command.

## Desktop and ACP commands

- `/swarm [2-4] goal` runs a planner, two to four concurrent workers (three by default), and a synthesizer.
  The current session waits for the result. Use Stop or ACP `session/cancel` to interrupt the run.
- `/swarm status` reads the latest finished run in this session, including each worker's report.
  Reopening the conversation preserves the last snapshot under `.state/swarm.json`.

The controller supplies up to 6,000 characters from the last six user and assistant messages. It applies a
300-second timeout and retains the final answer in the conversation. The model service receives the goal,
the bounded context and the generated work products. Do not include secrets in the task.

The design takes inspiration from the [Antigravity agent manager](https://developers.googleblog.com/build-with-google-antigravity-our-new-agentic-development-platform/).
Workers can execute commands and change files. The session's tool restrictions and approval hooks still apply.
Commands run one at a time while workers can reason in parallel. Assign separate files to each worker to avoid
conflicting edits. Stopping a run does not revert completed changes. A tool result may be sent to the selected
model on a subsequent turn. Keep secrets outside the working folder.

Snapshots have `id`, `state`, `workers`, `result`, and `error`. Worker records have integer `id`, `task`,
`state`, `result`, and `error`. Results and errors are strings or `None`. The top-level active states are
`planning`, `running`, `synthesizing`, and `cancelling`; terminal states are `completed`, `partial`, `failed`,
`cancelled`, and `timed_out`. Worker states are `pending`, `running`, `completed`, `failed`, `cancelled`,
and `timed_out`. A `partial` run has a synthesized result and at least one failed worker. If synthesis fails,
the run is `failed` and the individual reports remain available. A cancelled or timed-out run has no synthesized
result. Render all plan and report text as untrusted model output.

## Boundaries

There is one active run per manager and at most eight retained snapshots. Each worker can make up to six model calls, subject to the session's lower turn limit.
Allow for the planner and synthesizer in addition to worker calls. The initial goal and explicit context together
are limited to 24,000 characters. Worker reports are limited to 8,000 characters each. A controller without
a parent agent or available tools falls back to text analysis.

Cancellation interrupts active native requests where supported. The manager waits for local cleanup before
accepting another run. Provider usage estimates can lag or omit requests where the service returns no usage.
