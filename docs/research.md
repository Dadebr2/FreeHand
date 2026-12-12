# Public web reader and research

The reader makes direct, anonymous HTTPS requests to public sites and extracts text and links. The research command
reads URLs you provide, then asks the session's selected model to synthesize their text. Both are local commands in an
authenticated FreeHand session; neither is a tool the model can call.

| Command | What it does |
| --- | --- |
| /browser open &lt;https-url&gt; | Read a page and show the first 3,000 characters of text. |
| /browser links | Show the current page's numbered HTTPS links and destinations. |
| /browser follow &lt;number&gt; | Open a numbered link, applying the same checks as open. |
| /browser text [page] | Show a numbered chunk of text from the current page. |
| /browser find &lt;phrase&gt; | Show up to ten literal matches, ignoring case. |
| /browser crawl &lt;https-url&gt; | Visit up to five pages in link order, starting at this URL. |
| /browser clear | Forget the current page. |
| /research &lt;question&gt; -- &lt;https-url&gt; [&lt;https-url&gt; ...] | Synthesize up to five URLs. |

For example, enter **/browser open https://www.iana.org/help/example-domains**, then **/browser links**. Or enter
**/research What are example domains for? -- https://www.iana.org/help/example-domains**. The two hyphens separate your question from its URLs.
You choose the sites; no search service receives the question. Enter public sources only. Addresses (including query
strings) go to their destination; avoid links that contain access tokens, personal data, or other confidential
information.
Research sends your question and short page excerpts to the selected provider and can incur provider charges. The
provider's own data policy still applies. With a session cost limit, research starts no model call once the recorded
total reaches the limit. An admitted call can cross the limit because its cost is only known after it runs.

Research numbers the pages that returned usable text and shows their final URLs. Findings include a verbatim excerpt
from each cited page, checked against the normalized text actually passed to the model. If a page cannot be read, it is
reported separately. If the provider is unsupported or a response fails citation validation, the command still shows the
retrieved sources and sample text. A matched quote makes a finding traceable; check the page to assess whether it
supports the finding and whether the source is reliable. Sources appear as inert text; copy a URL to inspect it yourself.
Pages are untrusted and may contain misleading information or instructions.

The reader accepts HTML, XHTML and plain text over HTTPS on port 443. It checks every DNS answer, connects directly to
a validated numeric address, verifies TLS for the hostname and rechecks all redirects. Malformed links are skipped
without hiding page text; a malformed redirect stops that fetch. The crawl follows normal links
on the starting host only, skipping query URLs and links marked as downloads. It uses GET without cookies, credentials,
proxies or referers. It does not execute JavaScript, submit forms or load inline resources, so sites that require a
login, render in JavaScript, serve unsupported document types (including PDF), or block anonymous requests may not be readable.
A page has an eight-second read budget, a 1 MiB uncompressed body limit and up to three redirects. Commands have a
shared 22-second browsing budget. The current page keeps at most 64,000 extracted characters and 20 links until it is replaced or
cleared.

Research synthesis supports the session's selected Chat Completions or Responses model. It sends a separate, bounded
request (up to 45 seconds) to that model's configured endpoint, with its normal provider credential. HTTPS is required
except for an explicitly configured loopback HTTP provider. There are no redirects, project prompts, arbitrary provider
request overrides, session history, attachments, or tools in this call. Stopping a command does not undo requests that
already reached a site or provider. An incomplete model response is not used for findings. Chat replies must explicitly
report a normal finish, even when the event stream ends with a done marker. The session records any usage returned to
the command, including on incomplete replies. A request can incur charges even when no usage reaches the command.

## Desktop and T3

Use one direct text message without queuing or attachments. The last page belongs to the active session controller
and is cleared when that controller closes. Open a page again after switching between Desktop and ACP. Usage from
research counts toward the session totals, even though the provider conversation and its context meter stay separate.
