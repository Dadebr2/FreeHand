# Freehand Community for Windows · 0.6 delivery

The public checkpoint log is the [commit history](https://github.com/Dadebr2/FreeHand/commits/delivery/0.6).
The baseline is 0.2.2 (`165c1ae`). Each checkpoint describes its scope and verification.
A development commit does not indicate that a release is ready.

| Milestone | Acceptance criteria |
| --- | --- |
| 0.3 | Cold launch feedback and recovery, safe restore preview, contextual usage, explicit compaction, queued input, background jobs, diagnostics, Brazilian Portuguese and privacy checks |
| 0.4 | Supervised teams, live status, independent models and review, isolated edits, messages, resumption and usage |
| 0.5 | Local memory search and editing, confirmed learning, opt-in skills, compatible plugins, MCP management and OAuth |
| 0.6 | Planning, verifiable goals, review, local schedules, browser, sourced research, handoff and model profiles |

## Release checks

- Keep Windows native, Electron and the T3 ACP adapter on the same packaged CLI.
- Run offline tests with synthetic data. Check real service interactions separately in isolated profiles.
- Protect existing conversations, credentials, configuration and the explicit-only loading of personal skills.
- Publish only source, documentation, synthetic tests and verified release assets. Keep machine details and logs private.
- Verify Windows builds, packaged CLI and ACP startup, versions and SHA-256 digests.
- Record tested behavior and known limitations in the release notes.

## Checkpoints

| Checkpoint | Scope |
| --- | --- |
| [CP00](https://github.com/Dadebr2/FreeHand/commit/42bf39e) | Delivery scope and acceptance criteria |
| [CP01](https://github.com/Dadebr2/FreeHand/commit/9204a9a) | Context, compaction, diagnostics and Git privacy checks |
| [CP02](https://github.com/Dadebr2/FreeHand/commit/6800a08) | Recovery preview, jobs and follow-up queue |
| [CP03](https://github.com/Dadebr2/FreeHand/commit/3511230) | [0.3.0](https://github.com/Dadebr2/FreeHand/releases/tag/v0.3.0) · Windows startup and Brazilian Portuguese |
| [CP04](https://github.com/Dadebr2/FreeHand/commit/59fddf3) | Supervised teams, worker controls and review |
| [CP05](https://github.com/Dadebr2/FreeHand/commit/5d2317b) | [0.4.0](https://github.com/Dadebr2/FreeHand/releases/tag/v0.4.0) · Model Lab, project profiles and usage |
| [CP06](https://github.com/Dadebr2/FreeHand/commit/19ac53f) | Scoped memories, local history and confirmed learning |
| [CP07](https://github.com/Dadebr2/FreeHand/commit/dca0d6a) | Explicit extension imports and MCP sign-in |
| [CP08](https://github.com/Dadebr2/FreeHand/commit/e32ecd4) | [0.5.0](https://github.com/Dadebr2/FreeHand/releases/tag/v0.5.0) · Packaged Electron and ACP acceptance |
| [CP09](https://github.com/Dadebr2/FreeHand/commit/133d58a) | Plans, verified goals, independent review and handoff |
| [CP10](https://github.com/Dadebr2/FreeHand/commit/99a466b) | Confirmed schedule previews and a Desktop poller |
| [CP11](https://github.com/Dadebr2/FreeHand/commit/fc68be6) | HTTPS reader, cited research and shared usage |
| [CP12](https://github.com/Dadebr2/FreeHand/commit/3fcb468) | Guided actions, preservation of drafts and attachments |
| [CP13](https://github.com/Dadebr2/FreeHand/commit/908a992) | Windows sharing conflicts on session reads and OAuth checkbox layout |
| [CP14](https://github.com/Dadebr2/FreeHand/commit/d9543fe) | [0.6 candidate guide in Portuguese](guia-0.6.md) and aligned package versions |
| [CP15](https://github.com/Dadebr2/FreeHand/commit/e47c9e9) | Local command help, Portuguese descriptions and tested public research example |
| [CP16](https://github.com/Dadebr2/FreeHand/commit/af665f2) | Check full outgoing Git messages separately from added line content |
| [CP17](https://github.com/Dadebr2/FreeHand/commit/a1a48b2) | Share idle team control across Desktop and ACP, keeping live grants exclusive |
| CP18 | Exercise the silent installer, Start menu target, installed Electron and ACP before upload |

The [Windows workflow](https://github.com/Dadebr2/FreeHand/actions/workflows/windows-installer.yml) records the tested commit, results and packaging checks. Each release identifies its source commit and includes checksums for manual downloads. A published preview is never overwritten.
