# Freehand Community for Windows · 0.6 delivery

The public checkpoint log is the [commit history](https://github.com/Dadebr2/FreeHand/commits/delivery/0.6).
Work starts at 0.2.2 (`165c1ae`). Each checkpoint describes its scope and verification.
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
