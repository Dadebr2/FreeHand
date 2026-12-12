# Swarm 2.0 Teams dialog

The Teams dialog shows a run's state, workers, review and final answer while the run continues in the background.
Closing the dialog does not stop a run. Reopen it to follow the latest run or select a specific run in the history.

## Integration

1. Load `teams.css` after the main Web stylesheet and `teams.js` as a classic script before calling its entrypoint.
   The assets register the dialog without changing the page layout or issuing requests on load.
2. Wire the Teams menu and `/teams` command to `window.FreehandTeams.open(view.session, api)` after resolving an
   active session. Pass the existing authenticated `api(path, body)` helper. Let it resolve the response JSON or
   reject on HTTP errors. The dialog uses the document language at open (PT-BR for Portuguese, English otherwise).
3. Call `window.FreehandTeams.close()` on app-managed session changes and exits implemented with `pushState` and
   `replaceState`. The dialog also closes on browser history navigation, hash changes and page exit. It ignores late
   responses from the old view. The API wrapper does not support abort signals, so a request already sent may finish.

The dialog sends JSON actions to `/api/sessions/<encoded sid>/teams`.
`state` and mutations return `{jobs, job, profiles,
trusted}`, with the job list and full snapshot from `SwarmSupervisor`.
For a specific `state` or job mutation, return
that run's snapshot; for `start`, return the run that request created. Profile mutations may return the latest run.
The `catalog` response is `{models: [{id, efforts: string[]}], skills: string[]}`. Keep the route authenticated and
scope all reads, mutations and catalog lookups to the calling owner and session. Trust in the UI gates controls;
the host validates authorization, with tools off by default and worktrees available only with tools.

## Operation

- **Activity:** choose quick setup or a saved team profile, enter a goal, and start. Worker cards show the assigned
  task, model, effort, progress, usage, errors, available report and any worktree path. A reserved worktree path
  does not imply the directory was created. Review and final answer expand on demand.
- **Controls:** choose the whole team or one worker. Pause and cancel apply to the selected target. Cancellation
  requires confirmation. Messages reach unfinished workers on a later model request; redirection replaces one
  worker's assignment. A worker paused individually can be resumed after any team pause is lifted. An interrupted
  workspace that needs acknowledgement requires a fresh inspection before resuming the affected scope.
- **Team builder:** edit one to four roles and optionally a reviewer. An explicit model unlocks that model's listed
  efforts; leaving it unset uses the session model. Select named skills from the catalog. Saved selections missing
  from a later catalog are marked unavailable and can be replaced. The profile needs to be saved before it appears
  in the start form. Run snapshots retain the configuration they started with.

Wall time follows the run timestamps. Attempt time aggregates finished attempts; totals can exceed wall time because
workers run in parallel. The live worker timer measures time observed by this view because attempt start timestamps
are not exposed. Tokens and cost update as usage is reported; unknown prices are labeled and any known subtotal is
shown separately. Progress counts workers that reached a terminal state, including stops and failures.

## Offline verification

From the checkout: `node --test tests/web_teams.js` and `node --check src/freehand/web/teams.js`. The Node harness
uses a DOM stand-in and synthetic snapshots. It covers payloads, catalog and profile editing, trust, recovery,
plain text rendering and polling races. It does not launch Desktop, a browser, or a model. Verify the menu wiring,
keyboard flow and visual layout in an isolated Desktop build after integration.
