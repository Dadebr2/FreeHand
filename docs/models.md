# Model Lab (FreeHand Community 0.4)

Select a saved connection, choose a model from its catalog or enter an ID, and optionally choose an advertised
reasoning effort. **Refresh catalog** asks a compatible connection for its current list, unless that connection
has a manually saved list. The panel distinguishes live, cached, saved, and fallback lists. Being listed does
not confirm that a model can generate a response.

- **Run availability test** sends a fixed short text and reports elapsed time and any reported usage. This tests a
  completed request; it does not measure first token latency.
- **Compare** sends only the entered text, once to each of two to four distinct connection/model/effort selections,
  concurrently. Review the destination list and confirm the send. The lab does not inject files, enable tools,
  save answers, or retry requests. The service may still log or charge for them.
- **Favorites** are shortcuts for the selected project or a named task within it. **Profiles** select a primary
  model and optional effort for a new conversation. An exact task key takes precedence over the project default.
  A blank task key edits the project default. These settings do not modify the global model or an open conversation.
- **Failover** is optional per profile. Choose another model on the same saved connection, API, endpoint, and
  account. FreeHand can select it once, before a conversation or prompt runs. By default only a specific model
  denial from a probe made within 60 seconds in the same process can trigger this choice. An edited route requires
  reviewing and saving the profile. Timeout, a missing catalog entry, and an existing conversation never qualify.
  The client identifies the fallback before the first turn.
- **Usage** groups recorded project calls by reported model, provider and connection, using the requested model
  when the provider omitted it. Older records may not identify the provider or connection. The latest conversation
  request shows provider input tokens separately from the configured context limit and excludes compaction calls.
  A missing count stays unreported. Totals include recorded compaction calls and exclude isolated lab requests.
  The report marks partial history when journal limits are reached or files cannot be read.

The lab transport supports compatible Responses and Chat Completions with API keys or no auth. Other providers
can still be selected in profiles and used normally in sessions. Isolated calls have a 15-second response deadline,
a 512 KiB response cap, and at most 256 requested output tokens per model. A timed-out request may have reached
the gateway, and FreeHand does not retry it. A service can return no visible text if reasoning consumes the output
budget. Preferences live under the FreeHand home, in a separate file keyed by the canonical project folder.

## Desktop and T3

Use the conversation menu or type `/lab` on Desktop. See [the panel guide](labui.md).
To manage the same profiles from either client, use `/model-lab help`. For example:

```text
/model-lab overview
/model-lab catalog {"connection":"current","refresh":true}
/model-lab profile {"task":"review","primary":{"connection":"current","model":"MODEL"}}
/model-lab use review
/model-lab usage
```

Substitute an actual saved connection ID and model. Use `/model-lab use` before the first prompt in a new
conversation. It selects the project default if no task key is supplied. An unknown key is rejected.
For ACP hosts, the optional `_meta["freehand/profileTask"]` on `session/new` selects an exact saved profile.
An explicit model, connection or reasoning effort when starting a session takes precedence over the automatic
project default. Worktree conversations on Desktop share their selected project's preferences.
Choosing a different task later does not change existing sessions or the global connection.

Desktop asks before the first send if the saved fallback is selected. ACP announces a fallback in a local
message and includes the selection in its new session metadata. Automatic selection never retries an existing
request. Client commands are local controls. Probe and comparison send only the specified test input.
Usage for tools such as background teams and Model Lab is shown separately from the conversation journal.
