# Memory Center (Freehand Community 0.5)

Memory is local to the active Freehand profile. The Memory Center can add, filter, edit, move and delete notes. User
notes (called global by the CLI) apply across that profile. Project notes follow the selected project, including its
worktrees. Conversation notes only apply in that conversation. In a conversation without a project, the default scope
is that conversation; in a project, the default is the project.

## Notes and learning

- /remember TEXT, /memory [FILTER] and /forget ID continue to work. With a known conversation, /remember accepts
  --global (or --user), --project and --session. The Memory Center works with the same notes and IDs.
- Learning is off by default. Turn it on in Settings, then write a single-line request beginning with “Remember that…”
  or “Lembre que…”. Only that user's explicit request can yield a proposal. Freehand does not infer memories from
  arbitrary chats, tool output, history searches or assistant summaries. The filter rejects common sensitive patterns;
  still review each candidate before saving. Proposals belong to that session and server process, expire after one hour,
  and stay in RAM until “Confirm and save”. Dismissal and turning learning or retrieval off remove pending proposals.
- Automatic retrieval uses relevant saved notes as part of the initial model request, as before. This can send those
saved notes to the model provider you selected. Manual mode only retrieves through explicit preview; you decide whether to
  copy text into a message. Off disables new retrieval and proposals but leaves notes open for editing and deletion.
  Changing the
  setting or deleting a note does not remove content already sent or written into a previous model transcript.
- The context limit ranges from 0 to 1,800 characters, including tags, escaping and newlines. Zero disables retrieval.
  Freehand ranks up to 200 recent eligible notes and includes up to five that fit. The default is automatic, limit
  1,800,
  lexical ranking. With no query match the ranking falls back to newest eligible notes, preserving prior behavior.

The existing notes table, IDs, global marker and folder keys are unchanged. The settings table is additive. Legacy notes
with a worktree's own folder key remain available in that worktree; new project notes use the selected project's key.
Legacy standalone notes shared one ambiguous bucket. In a conversation without a project, use /memory --legacy [FILTER]
to view them or /forget --legacy ID to delete them. They are excluded from session-aware searches and recall.

## Local embedding file

Settings can enable optional word embeddings. Place a trusted UTF-8 word2vec **text** file named
**memory-embeddings.txt** directly under FREEHAND_HOME. Nothing is downloaded; no dependency, API, executable or model
server is used. The first line is the vocabulary count and dimension (for example, “3 2”). Each subsequent line contains
one word and its space-separated float vector. The file may be up to 32 MiB, 50,000 words, 384 dimensions and 1.5
million
coordinates. Use a vocabulary for the language and domain of your notes. This is an inexpensive approximation of
semantic similarity: matching words rank first, and cosine similarity of word-vector averages can rank synonyms among
ties. Missing, invalid, too large or out-of-vocabulary vectors fall back to normalized offline word matching.

## Search conversation history

Choose this conversation, the project or the whole profile, then enter up to 20 words. Search matches text without case
or accent distinctions, with all terms in the same message. This is a bounded scan on demand: no full transcript, copied
history, persistent index, prompt injection or provider request is needed. Freehand uses the conversation journal (with
rewinds applied) and falls back to the transcript, excluding tool output, reasoning, attachments and injected opening
context. Large, unreadable or numerous files may yield partial results. Each source returns short excerpts for up to 36
messages, not an export. Freehand reads at most 500 candidate sessions, 12 MiB per file and 48 MiB per request.

For T3 Code, explicitly select “Include local T3 Code history”. It applies to project or user searches; conversation
scope
refers to a Freehand session only. The server tries ~/.t3/userdata/statev2.sqlite and, for older installs,
~/.t3/userdata/state.sqlite. Set FREEHAND_T3_HISTORY_DB in the Freehand process to an absolute path to use a different
local database or stable backup. The path never comes from a browser request. The adapter has readers for the v2 message
projection and legacy thread/message projection. Project searches require an exact canonical path match with the T3
project
root after path formatting is normalized; there are no fuzzy matches. Deleted threads and superseded legacy thread
projections are excluded. It opens the
file read-only in immutable SQLite mode to avoid T3 side effects and flags a nonempty WAL as potentially partial. Close
T3
and let it checkpoint, or point at a stable SQLite backup, to search persisted history reliably. Unknown layouts are
shown
as unsupported. This is local message search, not provider-history import or a conversion of T3 threads into Freehand.

## Desktop and T3

Use the conversation menu or `/memories` to open the Memory Center. For T3, use `/memories help` and
`/memories overview`. Data is scoped to the requesting session. A learning proposal can be accepted with
`/memories confirm {"proposal":"ID","scope":"session"}` in that session. Pending proposals only last in
the current process. The Desktop and ACP providers share saved notes under a shared FreeHand profile.

Settings changes are explicit and require the current `settings_revision`. Reload before retrying a stale
change. For example, take the revision from overview and replace REV in
`/memories settings {"settings_revision":"REV","settings":{"mode":"manual"}}`. Manual mode prevents automatic
recall on new turns. It cannot remove information already submitted in the context of earlier conversations.
