# Local objectives

These commands run only when typed by the user. They do not run on session open, in a normal model turn, or when an
assistant reply contains a command. The normal `/review` command still reviews uncommitted changes as before.

## Make a plan

```text
/plan set ["Reproduce the failure with a small fixture", "Fix the parser", "Run the focused tests"]
/plan add Record the validation result
/plan done 1
/plan reopen 1
/plan status
```

The numbered steps are local to this session. `set` replaces the list. Update it as the work changes; opening a plan
or marking a step does not start work or send anything to a model.

## Work toward a goal

```text
/goal set {"objective":"Reject empty input without crashing","criteria":["Empty input returns a documented error","Focused parser tests pass"]}
/goal run 2
/goal status
/goal verify 1 Reproduced with the empty-input fixture; parser returned the documented invalid-input error.
/goal verify 2 Focused parser suite passed: 12 tests, including the empty-input regression.
```

Keep criteria observable. `set` replaces the goal and its evidence. With `run`, the session's selected model and effort
carry into an isolated turn with the goal, criteria, operator evidence, and last report. A new run starts a new turn;
iterations within a run retain that turn's tool results. The parent conversation and remembered context are not
copied to the run. Workspace tools require a trusted project, permission from the parent session, and a checkpoint.
The runtime checks project trust again when the checkpoint opens, before running the parent shell hooks. The model can
modify the workspace within those permissions. A goal can still produce a text report when tools are unavailable.

`run` defaults to two iterations; choose one through four. Each iteration allows at most six model loop calls, and
one run admits at most twelve shell calls. A run has a three-minute deadline and respects any smaller configured
turn limit and the remaining configured spending limit. One request can cross the spending limit. The run stops when
the model asks for verification, reports a blocker, repeats its previous report, or reaches a limit. Use **Stop** to
interrupt it. A hook already running can take until its configured timeout to stop the turn. A stop or process failure
can leave workspace changes; inspect them before starting another run. No run restarts on its own.

Model reports are proposals. Use `verify NUMBER EVIDENCE` only after you observe the result, with a test, command
receipt or artifact reference. FreeHand records that you verified it; it does not validate the evidence text or convert
model claims into acceptance. All criteria need evidence to mark the goal complete. Use `reopen NUMBER` if a check
needs to be repeated.

## Ask for an independent review

```text
/review --independent --model REVIEWER_ID --effort high -- Scope: parser error handling. Evidence: [paste a focused diff or excerpt with file and line references here]
```

Select a different model from the current connection. FreeHand resolves the provider, endpoint, account and model
that each request would use. It rejects local aliases that would send the same model to the same destination, including
an account deployment name or a Chat request's model override. Aliases known only to the remote service cannot be
checked locally. FreeHand checks the saved or cached catalog when available;
a connection without a catalog or gateway can use an explicit ID on the same provider. For a gateway, refresh the
picker first if the model is missing. Optional effort must be listed for that model. Only the
material after the standalone `--` is sent as the request. The reviewer uses a fresh context and has no tools. It
does not collect the repository diff, transcripts, attachments, or other project files. Inspect pasted evidence for
sensitive material before sending. The result is advisory and identifies the supplied evidence by SHA-256.

## Hand off to another local session

```text
/handoff send TARGET_SESSION_ID {"summary":"Parser fix prepared","status":"Focused tests passed; integration pending","tasks":["Review the regression fixture","Check the public error message"]}
```

Use the exact ID of another local session under the same project. Copy the receipt displayed by the command. In the
destination session, use:

```text
/handoff receive SOURCE_SESSION_ID RECEIPT_ID
/handoff show RECEIPT_ID
```

The first command stages only the three fields you wrote. The destination gets its local copy upon explicit receipt.
No transcripts, settings, files, images, or tools are transferred. Receiving does not put anything in model context or
change either conversation. To give those details to a model later, choose what to send in a new message. After receipt,
the local copy is available even if the source session goes away.

## Desktop and T3

Use a single text message in an idle session without attachments. The desktop and T3 adapter use the same local
worker, session lock and usage journal. The result is displayed locally. It is not automatically added to the
provider transcript. An independent review or a goal can add to session usage even when its text is kept separate.

State is stored per session under its private `.state/objectives` directory using atomic replacement. Handoffs
address existing exact local session IDs and compare the canonical selected project directory (a worktree can share
its parent project). They read only the selected source receipt and write the destination copy under the destination
lock. The host should protect session directories as user data; they are not a security boundary against local
processes with access to the user's profile.
