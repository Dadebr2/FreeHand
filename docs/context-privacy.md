# Context and publication checks

In Desktop or ACP, type `/budget` to compare the last reported prompt size with a local character-based estimate.
It includes the system prompt and tool definitions. The session insights panel counts the saved transcript only.
A skill file read through a tool counts as tool output. The category estimates are not billing records.

`/compact` explicitly asks the current model for a structured summary of earlier messages, decisions, constraints,
open tasks and next steps. It uses the existing compaction settings and archives the original before replacement.
Recent items remain intact. Too little history, a failed request or a larger summary leaves the transcript intact.

`/doctor` checks local configuration, command availability and cached catalog size. It does not execute MCP servers.
`/doctor --live` also requests the current connection's catalog. A stale cache is not a successful network check.

`/privacy` checks Git identity and added text in the index, and `/privacy --outgoing` checks local commits outside
remote-tracking branches. The Desktop Git panel runs checks when committing, pushing and creating a PR. Review
the index after a failed commit-all, since it stages files before checking. The panel blocks likely e-mail addresses,
personal directories, private profile files and common credentials. Use a GitHub noreply identity for public work.

This is a local heuristic. Review binaries, generated files, large patches and destination-specific history separately.
It cannot intercept external Git clients, model shell commands or uploads. Repository hooks remain independent.
