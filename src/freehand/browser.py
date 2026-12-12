"""Text extraction and session-local navigation for the public reader."""
from __future__ import annotations

import re
import unicodedata
from collections import deque
from dataclasses import dataclass
from html.parser import HTMLParser
from time import monotonic

from freehand import browser_transport as net

MAX_PAGES = 5
MAX_LINKS = 20
MAX_LINK_URL = 512
MAX_TEXT = 64_000
COMMAND_SECONDS = 22
USAGE = ("Use /browser open <https-url>, /browser links, /browser follow <number>, "
         "/browser text [page], /browser find <phrase>, /browser crawl <https-url>, or /browser clear.")
_BLOCK = set("address article aside blockquote br dd div dl dt figcaption figure footer h1 h2 h3 h4 h5 h6"
             " header hr li main nav ol p pre section table tr ul".split())
_HIDE = set("script style iframe form template noscript object svg canvas video audio".split())
_VOID = set("area base br col embed hr img input link meta param source track wbr".split())


def display_text(text: str) -> str:
    return "".join(c if c in "\r\n\t" or not unicodedata.category(c).startswith("C") else " " for c in text)


def literal(text: str) -> str:
    # FreeHand's Markdown renderer looks up remote favicons for normal links. Keep all source/output text inert.
    fence = chr(96) * 3
    return fence + "text\n" + display_text(text).replace(chr(96), "\u02cb") + "\n" + fence


def one_line(text: str) -> str:
    return " ".join(display_text(text).split())


@dataclass(frozen=True)
class Page:
    url: str
    title: str
    text: str
    links: tuple[tuple[str, str], ...] = ()


class _HTML(HTMLParser):
    def __init__(self, url: str):
        super().__init__(convert_charrefs=True)
        self.url = url
        self.title: list[str] = []
        self.body: list[str] = []
        self.links: dict[str, str] = {}
        self.in_title = False
        self.in_head = False
        self.hidden_tag: str | None = None
        self.hidden_depth = 0
        self.anchor: str | None = None
        self.label: list[str] = []

    def handle_starttag(self, tag, pairs):
        if self.hidden_tag:
            if tag == self.hidden_tag:
                self.hidden_depth += 1
            return
        attrs = dict(pairs)
        if tag in _HIDE or "hidden" in attrs or attrs.get("aria-hidden") == "true":
            if tag not in _VOID:
                self.body.append("\n")
                self.hidden_tag, self.hidden_depth = tag, 1
            return
        if tag == "title":
            self.in_title = True
        elif tag == "head":
            self.in_head = True
        elif tag == "body":
            self.in_head = self.in_title = False
        elif not self.in_head and tag == "a":
            self._finish_link()
            href = (attrs.get("href") or "").strip()
            if href and not href.startswith("#") and "download" not in attrs and len(self.links) < MAX_LINKS:
                self.anchor = href
        elif not self.in_head and tag in _BLOCK:
            self.body.append("\n")
        elif not self.in_head and tag in ("th", "td"):
            self.body.append("  ")

    def handle_endtag(self, tag):
        if self.hidden_tag:
            if tag == self.hidden_tag:
                self.hidden_depth -= 1
                if not self.hidden_depth:
                    self.hidden_tag = None
            return
        if tag == "title":
            self.in_title = False
        elif tag == "head":
            self.in_head = self.in_title = False
        elif tag == "a":
            self._finish_link()
        elif not self.in_head and tag in _BLOCK:
            self.body.append("\n")

    def handle_data(self, data):
        if self.hidden_tag:
            return
        if self.in_title:
            self.title.append(data)
        elif not self.in_head:
            self.body.append(data)
            if self.anchor:
                self.label.append(data)

    def _finish_link(self):
        if self.anchor:
            try:
                url = net.linked(self.url, self.anchor).url
                if url != self.url and len(url) <= MAX_LINK_URL:
                    self.links.setdefault(url, one_line("".join(self.label))[:140] or "Untitled link")
            except net.BrowseError:
                pass
        self.anchor, self.label = None, []


def extract(url: str, mime: str, charset: str | None, body: bytes) -> Page:
    # Arbitrary Python codecs are not page encodings; keep decoding bounded and predictable.
    encodings = {"utf-8", "utf8", "utf-8-sig", "utf-16", "utf-16le", "utf-16be", "iso-8859-1", "latin-1",
                 "ascii", "windows-1252", "cp1252"}
    encoding = (charset or "").lower()
    if encoding not in encodings and mime != "text/plain":
        match = re.search(rb"<meta\s[^>]{0,300}?charset\s*=\s*['\"]?([a-z0-9_-]+)", body[:1024], re.I)
        if match:
            encoding = match[1].decode("ascii").lower()
    if body.startswith((b"\xff\xfe", b"\xfe\xff")):
        encoding = "utf-16"
    elif body.startswith(b"\xef\xbb\xbf") or encoding not in encodings:
        encoding = "utf-8-sig"
    decoded = body.decode(encoding, errors="replace")
    title, links = "", ()
    if mime != "text/plain":
        parser = _HTML(url)
        try:
            parser.feed(decoded)
            parser.close()
            parser._finish_link()
        except (AssertionError, ValueError):
            raise net.BrowseError("Could not extract text from the HTML page.") from None
        title = one_line("".join(parser.title))[:200]
        decoded = "".join(parser.body)
        links = tuple((label, url) for url, label in parser.links.items())
    text = "\n".join(line for raw in decoded.splitlines() if (line := one_line(raw)))[:MAX_TEXT]
    return Page(url, title, text, links)


def read(url: str, deadline: float, *, origin: str | None = None) -> Page:
    return extract(*net.fetch(url, deadline, origin=origin))


def stopping(ctl) -> bool:
    return bool(getattr(ctl, "stopping", False) or getattr(ctl, "closed", False))


def _crawl(ctl, url: str, deadline: float) -> str:
    start = net.target(url)
    if "?" in start.path:
        raise net.BrowseError("Crawl requires a starting URL without a query.")
    pending, seen, output = deque([start.url]), set(), []
    for _ in range(MAX_PAGES):
        while pending and pending[0] in seen:
            pending.popleft()
        if not pending or stopping(ctl) or monotonic() >= deadline:
            break
        current = pending.popleft()
        seen.add(current)
        try:
            page = read(current, deadline, origin=start.host)
        except net.BrowseError as exc:
            output.append(f"{current}\n  {exc}")
            continue
        seen.add(page.url)
        if not output:
            ctl._research_browser_page = page
        output.append(f"{page.url}\n  {page.title or '(Untitled)'}\n  {one_line(page.text)[:240] or '(No text)'}")
        for _, link in page.links:
            next_page = net.target(link)
            if next_page.host == start.host and "?" not in next_page.path and link not in seen:
                pending.append(link)
    if stopping(ctl):
        status = "Crawl stopped."
    elif pending:
        status = "Crawl reached its page or time limit."
    else:
        status = "Crawl finished."
    return "Untrusted web content. " + status + "\n\n" + literal("\n\n".join(output))


def _view(page: Page, number: int = 1) -> str:
    size = 3000
    total = max(1, (len(page.text) + size - 1) // size)
    if not 1 <= number <= total:
        return f"Text page must be between 1 and {total}."
    text = page.text[(number - 1) * size:number * size]
    details = f"{page.title or '(Untitled)'}\n{page.url}\n\n{text or '(No extractable page text.)'}"
    return (f"Untrusted web content. Text {number}/{total}; {len(page.links)} links (/browser links).\n\n"
            + literal(details))


def _number(value: str) -> int:
    return int(value) if re.fullmatch(r"[0-9]{1,4}", value) else 0


def command(ctl, args: str) -> str:
    words = args.strip().split(maxsplit=1)
    action, value = (words + [""])[:2] if words else ("", "")
    deadline = monotonic() + COMMAND_SECONDS
    page = getattr(ctl, "_research_browser_page", None)
    try:
        if action == "clear" and not value:
            ctl._research_browser_page = None
            return "Browser page cleared."
        if action == "crawl" and value:
            return _crawl(ctl, value, deadline)
        if action == "open" and value:
            page = read(value, deadline)
            ctl._research_browser_page = page
            return _view(page)
        if action not in {"links", "follow", "text", "find"}:
            return USAGE
        if page is None:
            return "Open a page first with /browser open <https-url>."
        if action == "links" and not value:
            links = [f"{i}. {label}\n   {url}" for i, (label, url) in enumerate(page.links, 1)]
            if not links:
                return "No navigable HTTPS links were extracted."
            return "Untrusted web links. Choose a destination with /browser follow <number>.\n\n" + literal(
                "\n".join(links))
        if action == "follow":
            index = _number(value)
            if not 1 <= index <= len(page.links):
                return "Choose a link number from /browser links."
            page = read(page.links[index - 1][1], deadline)
            ctl._research_browser_page = page
            return _view(page)
        if action == "text":
            return _view(page, _number(value) if value else 1)
        if action == "find" and 1 <= len(value) <= 200:
            matches = re.finditer(re.escape(value), page.text, re.IGNORECASE)
            snippets = [one_line(page.text[max(0, m.start() - 85):m.end() + 85]) for _, m in zip(range(10), matches)]
            if not snippets:
                return "No matches in the extracted page text."
            return "Untrusted web content. Up to 10 matches.\n\n" + literal("\n\n".join(snippets))
        return USAGE
    except net.BrowseError as exc:
        return f"Browser: {exc}"
