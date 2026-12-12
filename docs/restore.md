# Session recovery and workspace rollback

Use `/checkpoint [label]` to save the workspace as it is now. `/checkpoint --list` shows the most recent manual
checkpoints and the recovery checkpoints made before applying a rollback. Use the full ID shown by the command:

1. Run `/rollback <id>` and review the files to be added, deleted, or modified and their available text diffs.
2. Run `/rollback <id> --apply` to make those changes. Editing the workspace after preview invalidates approval.
3. The result includes a recovery checkpoint ID. To reverse the rollback, preview and apply that ID in the same
   way. After an interrupted apply, use `/checkpoint --list` to find the newest “Before rollback to …” checkpoint.

An explicit checkpoint records regular workspace files up to 1 MiB each under the snapshot store's Git ignore
rules. Links, junctions, hard links, nested Git repositories, ignored files, and FreeHand's own storage are excluded.
Rollback refuses to replace an obstructing or excluded path. It stores the original bytes and basic permission bits
locally, deduplicates by content, and checks the manifest ID and file hashes before using them. It does not revert the
session, model context, or Git history, and never changes the project's Git index. Manual checkpoints are separate
from the per-turn `/undo` index and live under the session's `.state/recovery/`.

Use it with the workspace idle. The session lock excludes other operations in this session; it cannot coordinate
with editors, shell programs, or every writer in a different session. A later change to the previewed state requires a
new preview. Each file is rechecked just before writing, but outside programs can still race that check. A rollback
can finish only some files if the process stops or a write fails; the recovery checkpoint is saved before any changes.
Directories created to restore a file may remain empty after reversing the operation. File ownership, ACLs, alternate
streams, and extended attributes are outside the file format. If a path is now excluded or obstructed, move the
obstruction aside before recovery, or copy the relevant verified blob out of the recovery checkpoint manually. A
preview summarizes binary files and may abbreviate large text diffs. Apply is refused if the full changed path list
cannot be shown. Recovery data contains project file contents; it is retained with the session.
## Integration

- Add `checkpoint` and `rollback` with descriptions in `usercommands.LOCAL`. In
  `localcommands.run(ctl, name, args)`, when `name in recovery.COMMANDS`, return
  `recovery.run(ctl.snaps, name, args)` before the fallback to memory. ACP uses this same controller route;
  advertise both names. Web can use the same route. Terminal slash dispatch calls
  `recovery.run(self.snaps, name, args)`. Both routes should require an idle session, reject images and
  queueing, and make no provider call. The handler takes the session lock itself and returns local display
  text; do not append it to the model transcript. Render it as plain text with line breaks.
- In `ui.py`'s `replay(self, resumed=True, every=False)`, after filtering timeline entries, leave
  `self.hidden_steps = 0` for full replay. Otherwise call
  `entries, self.hidden_steps = session.replay_window(entries, REPLAY_STEPS)` before drawing the hidden-count
  notice. The helper accepts `kind` and `type` records, skips queued user messages as turn boundaries, and
  keeps an interrupted turn's saved partial reply. Ctrl+O can still show the whole history.
- For resilient reads in UI, web, and ACP, have `export.journal(d)` yield from `session.journal_rows(d)`.
  Markdown session export already uses it. It skips malformed or torn rows without rewriting the file.
  Keep the existing `Agent.submit(..., on_cancel=...)` cleanup under the runtime session lock.
- Replace the terminal's `self.snaps._save(entries[:-1])` with `self.snaps.drop(commit)` using the commit
  from the selected entry. Keep the existing session idle exclusion around the restore and drop.
- In `cli.py`'s `sessions rm` handler, put session and trace deletion inside `with session.locked(d):` after
  consent. Catch `session.SessionLocked` as a normal refusal and `EOFError` as no consent. `session.trash(d)`
  already acquires this lock, so do not nest it.

The replay window follows upstream #505, atomic index writes follow #488, and the session lock hook follows
#495. The existing `2bcb41f` (upstream #497) already covers #491's cancellation behavior.
