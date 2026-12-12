# Swarm 2.0 · FreeHand Community 0.4

Open **Teams** from the conversation menu or type `/teams` on Desktop. See [the panel](teamsui.md).
For both Desktop and the T3 ACP adapter, these commands work in a conversation:

```text
/swarm --async 2 --review Compare the two proposals
/swarm list
/swarm status <job>
/swarm pause <job> [worker]
/swarm resume <job> [worker] [--ack]
/swarm message <job> * Focus on the evidence
/swarm redirect <job> worker-2 Check the figures in the appendix
/swarm relay <job> worker-2 worker-1
/swarm cancel <job> [worker]
/team save pair {"roles":[{"id":"writer"},{"id":"editor"}],"reviewer":{}}
/swarm --team pair Summarize the differences
/team list
/team delete pair
```

Use the ID printed on submission. `relay` shares the first 2,000 characters of a completed report from the last
named worker with a pending worker (or `*` for all pending workers). Reports are identified as untrusted evidence.
Controls operate inside one conversation. A background run receives up to 6,000 characters from recent conversation
messages. Only the explicitly selected skills are read for a role. The selected connection receives these inputs.
Team profiles are private to the FreeHand home and shared across local sessions. Background totals appear per run.
A session with a cost limit must use the synchronous command.

Background work is text-only by default. Add `--tools` to allow native shell commands in the trusted working
directory, or `--worktree` to make one detached Git checkout per worker from HEAD. Inspect edits and integrate
them manually. Git worktrees share repository metadata and provide no security boundary for shell commands.
After an interruption, inspect the affected files before adding `--ack` to a resume command. Closing the panel
leaves the run active. Closing FreeHand can interrupt pending work.

When Desktop and ACP share a conversation, the host running a team keeps exclusive control until its workers
finish. Continue a paused team from that host. Opening the panel or listing completed runs releases the writer
after the request. Either host can then load the saved results or start a new team.

The existing synchronous `/swarm [2-4] goal` uses `freehand.swarm.SwarmManager` as before. Use
`freehand.swarm.SwarmSupervisor` for background jobs. The supervisor has no CLI, ACP or web dependencies.

## Host integration

Create one long-lived `SwarmSupervisor(state_dir, max_parallel=4)` per private storage directory, and reuse it
across commands or HTTP requests. The directory must support exclusive cross-process locking and atomic replacement.
Keep it outside a worktree source repo, out of public roots, and restricted to the host user. The supervisor
owns a lock until all running attempts drain. Call `close(timeout_s=5)` during shutdown; `False` means it is still
draining and retains the lock. Never open a second supervisor on the same directory to handle a new request.

```python
from freehand.swarm import SwarmSupervisor, TERMINAL_STATES

jobs = SwarmSupervisor(private_jobs_dir)
jobs.save_profile("comparison", {
    "roles": [
        {"id": "evidence", "instructions": "Verify the facts.", "skills": ["citations"],
         "model": "selected-model-id", "effort": "high"},
        {"id": "alternatives", "instructions": "Compare plausible explanations."},
    ],
    "reviewer": {"id": "verification", "model": "review-model-id"},
})
job_id = jobs.start("Evaluate the supplied evidence", model=trusted_session_model, cwd=workspace,
                    profile="comparison", context=selected_user_context,
                    resolve_model=trusted_catalog_lookup, resolve_skill=trusted_skill_text_lookup)
status = jobs.status(job_id)
if status["state"] not in TERMINAL_STATES:
    jobs.message(job_id, "Also account for the second exhibit.", worker_id="evidence")
```

`start` returns the ID after validation and the first checkpoint, without waiting for model responses. A profile
can be a saved name or an inline mapping. With neither, use `workers=1..4` (default 3) and `review=True` if desired.
By default a tool-free planner assigns tasks in role order. Pass `tasks={role_id: task, ...}` to skip it. The
reviewer gets the goal, context and worker reports in a fresh tool-free call; synthesis gets the reports and the
review. If a review or synthesis fails after workers succeed, status is `partial` and the surviving reports
remain available. Independent review is advisory and never runs commands, changes permissions or merges work.

Build the `model` mapping from the session and make `resolve_model(selector)` resolve against the currently
available, allowed provider catalog. Send only model and effort selectors from the UI; never take provider URLs,
authentication settings or capability configuration from the request. The supervisor checks `catalog_efforts` if
present. `resolve_skill(name)` returns the text of the named, trusted skill. Build it by looking up the name in
an allowlist visible to the user, not by accepting file paths. Resolve only explicit selections; omit automatic
skill listings from `worker_context`. The configured providers receive the supplied context as well as the
role-specific instructions and inputs described above. Only include content the user intends to share.

`list_profiles()` returns a mapping by name; `list_jobs()` returns summaries; `status(id)` returns a detached
JSON-compatible snapshot, or `None` for an unknown ID. Scope job APIs and state directories to the authenticated
owner, including read operations: checkpoints contain the goal, chosen context, role instructions, operator
messages and reports. Live model and credential configuration, skill file contents, hooks, provider transcripts
and complete shell logs are outside the job snapshots. Only supply inputs appropriate for local retention.
`usage(id)` aggregates the reported tokens, pricing and elapsed time
for each request stage, including retries. `elapsed_s` is completed attempt time; aggregate time adds parallel
attempts rather than measuring wall time. `requests` counts admitted calls; `model_calls` counts accounted
responses. `cost_known` and `usage_complete` indicate missing pricing or usage. `timeout_s` applies to each
attempt. `max_cost_usd` serializes admission for capped jobs; it stops after an unknown cost or once the configured
amount is reached. One admitted call may cross the limit. It cannot constrain the provider’s own billing.

## Operator controls and recovery

- `pause(id[, worker_id])` and `cancel(id[, worker_id])` request a stop and return a boolean. Wait for the
  attempt to drain before resuming. A job pause preserves individual pauses. Cancellation retains all evidence.
- `redirect(id, worker_id, task)` replaces an unfinished assignment and interrupts the old attempt. The replacement
  starts only after the old attempt drains. If the old attempt may have run shell commands, the worker stops as
  `interrupted` instead; inspect the workspace and resume it explicitly.
- `message(id, text, worker_id=...)` returns the note ID; omit the worker to address all unfinished workers.
  A worker picks up notes at its next model request. A late note can trigger up to two tool-free report follow-ups
  without replaying commands. Compare `delivered_message_id` with the message IDs and recipients to see which
  notes reached a model response. Workers communicate back through their status and reports.
- `resume(id[, worker_id])` requeues paused or interrupted work with the original authorization while it exists.
  After process restart, unfinished jobs show `interrupted` and do not start on their own. Pass a fresh trusted
  `model`, model and skill resolvers, and any shell authorization to `resume`. The selected model, endpoint,
  effort and selected skill contents must match the original. Completed stages and workers do not rerun.
  Starting an interrupted attempt begins a new turn; prior network requests might still have incurred a charge.
- For any interrupted worker with `needs_ack`, inspect its workspace and explicitly pass
  `acknowledge_workspace=True`. The supervisor never silently replays a potentially mutating attempt, even if the
  previous process stopped between authorizing and spawning the command.

## Optional shell and worktrees

Keep `allow_shell=False` for hosts that cannot hold a live parent gate. For authorized workspace execution,
pass `allow_shell=True`, the actual parent `Agent`, and a trusted `authorize(worker_id, workdir, command)` callback
which returns `None` to allow and any other value to deny. The parent must retain the checkpoint event in
`parent.tools_gate`, own the same workspace and permit bash. Keep its session and checkpoint lease alive until the
job drains; invoke its normal permission broker in the callback or the existing parent hook. Stock provider
overrides cannot expand the parent’s tools. The callback runs on a worker thread; make it bounded and safe to call
from there. Keep the user’s trust, consent, checkpoint and command scope checks in the host.

Use `isolation="worktree"` with the same live authorization to allocate a detached worktree per worker. Each starts
from the source `HEAD` commit recorded at submission, so dirty and untracked source files are not copied. Apply any
necessary snapshots or commits yourself before submission. Worktrees are separate copies with shared Git metadata,
and do not sandbox shell commands. Shell policy must enforce any required confinement; use text-only jobs where
you cannot grant shell access safely. The supervisor does not merge, stash, reset, remove, prune or force checkout.
Inspect and integrate changes yourself. Worker status exposes the allocated path even if creation failed or was
cancelled before the directory could be created. Worktrees that exist stay in place on failure, cancel
or restart. A directory created before its successful preparation was recorded is kept for manual inspection and
is never adopted or overwritten automatically. Git hooks and lazy fetching are disabled. Partial clones and repos with
configured checkout filters are rejected.
