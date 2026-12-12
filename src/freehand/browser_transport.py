"""Bounded, unauthenticated HTTPS GETs with public DNS validation and pinned sockets."""
from __future__ import annotations

import http.client
import io
import ipaddress
import re
import socket
import ssl
import threading
from dataclasses import dataclass
from queue import Empty, Queue
from time import monotonic
from urllib.parse import quote, urljoin, urlsplit

MAX_URL = 2048
MAX_BODY = 1024 * 1024
MAX_WIRE = MAX_BODY + 64 * 1024
PAGE_SECONDS = 8
MAX_REDIRECTS = 3
_REDIRECTS = {301, 302, 303, 307, 308}
_CONTENT_TYPES = {"text/html", "application/xhtml+xml", "text/plain"}
_DNS_SLOTS = threading.BoundedSemaphore(4)
_LOCAL_SUFFIXES = set("alt arpa corp example home internal intranet invalid lan local localdomain"
                      " localhost onion private test ts.net".split())
_LABEL = re.compile(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\Z")
_SPECIAL = tuple(ipaddress.ip_network(net) for net in (
    "168.63.129.16/32", "192.0.0.0/24", "192.88.99.0/24", "2001::/23", "2002::/16", "3fff::/20",
))
_GLOBAL_V6 = ipaddress.ip_network("2000::/3")


class BrowseError(ValueError):
    """A fixed, user-facing error that never includes raw data from the destination."""


def remaining(deadline: float) -> float:
    seconds = deadline - monotonic()
    if seconds <= 0:
        raise BrowseError("Browsing time limit reached.")
    return seconds


def public_ip(address: str) -> ipaddress.IPv4Address | ipaddress.IPv6Address:
    try:
        ip = ipaddress.ip_address(address)
    except ValueError:
        raise BrowseError("Invalid destination address.") from None
    if (not ip.is_global or ip.is_multicast or ip.is_reserved or "%" in address
            or (ip.version == 6 and ip not in _GLOBAL_V6) or any(ip in net for net in _SPECIAL)):
        raise BrowseError("Only public internet destinations are allowed.")
    return ip


@dataclass(frozen=True)
class Target:
    host: str
    authority: str
    path: str

    @property
    def url(self) -> str:
        return f"https://{self.authority}{self.path}"


def target(url: str) -> Target:
    if (not url or len(url) > MAX_URL or "\\" in url
            or any(c.isspace() or not c.isprintable() for c in url)
            or re.search(r"%(?![a-fA-F0-9]{2})", url)):
        raise BrowseError("Invalid HTTPS URL.")
    try:
        parts = urlsplit(url)
        host = parts.hostname
        if (parts.scheme != "https" or not host or parts.username is not None or "%" in parts.netloc
                or parts.port not in (None, 443) or parts.netloc.endswith(":")):
            raise ValueError
        if parts.netloc.startswith("[") and not re.fullmatch(r"\[[0-9a-fA-F:.]+\](?::443)?", parts.netloc):
            raise ValueError
        host = host.encode("idna").decode("ascii").lower().removesuffix(".")
    except (ValueError, UnicodeError):
        raise BrowseError("Use a public HTTPS URL on port 443, without credentials.") from None
    if ":" in host or re.fullmatch(r"[\d.]+", host):
        ip = public_ip(host)
        host = str(ip)
        authority = f"[{host}]" if ip.version == 6 else host
    else:
        labels = host.split(".")
        if (len(host) > 253 or len(labels) < 2 or not all(_LABEL.fullmatch(s) for s in labels)
                or re.fullmatch(r"(?:\d+|0x[a-f0-9]*)", labels[-1])
                or labels[-1] in _LOCAL_SUFFIXES or host == "ts.net" or host.endswith(".ts.net")):
            raise BrowseError("Use a public HTTPS hostname.")
        authority = host
    path = quote(parts.path or "/", safe="/%!$&'()*+,;=:@-._~")
    if path.startswith("//"):
        raise BrowseError("Ambiguous HTTPS path.")
    if parts.query:
        path += "?" + quote(parts.query, safe="/?%!$&'()*+,;=:@-._~")
    result = Target(host, authority, path)
    if len(result.url) > MAX_URL:
        raise BrowseError("HTTPS URL is too long.")
    return result


def linked(base: str, href: str) -> Target:
    # Reject malformed input before urljoin can discard controls or an ambiguous authority.
    if (not href or href.startswith("///") or "\\" in href or len(href) > MAX_URL
            or any(c.isspace() or not c.isprintable() for c in href)):
        raise BrowseError("Invalid link target.")
    try:
        url = urljoin(base, href)
    except ValueError:
        raise BrowseError("Invalid link target.") from None
    return target(url)


def _addresses(host: str, deadline: float) -> list:
    try:
        ip = ipaddress.ip_address(host)
    except ValueError:
        ip = None
    if ip is not None:
        return [public_ip(str(ip))]
    if not _DNS_SLOTS.acquire(blocking=False):
        raise BrowseError("Public DNS lookups are busy. Try again shortly.")
    result: Queue = Queue(maxsize=1)

    def lookup() -> None:
        try:
            # The trailing dot prevents system DNS search suffixes from changing the requested hostname.
            result.put(socket.getaddrinfo(host + ".", 443, type=socket.SOCK_STREAM, proto=socket.IPPROTO_TCP))
        except OSError:
            result.put([])
        finally:
            _DNS_SLOTS.release()

    try:
        threading.Thread(target=lookup, daemon=True).start()
    except RuntimeError:
        _DNS_SLOTS.release()
        raise BrowseError("Could not start public DNS lookup.") from None
    try:
        records = result.get(timeout=remaining(deadline))
    except Empty:
        raise BrowseError("Public DNS lookup timed out.") from None
    if not records or len(records) > 64:
        raise BrowseError("Could not resolve a public destination.")
    # Check every answer, even when the connection would have used only the first address.
    return list(dict.fromkeys(public_ip(record[4][0]) for record in records))


class _Wire(io.RawIOBase):
    def __init__(self, sock: ssl.SSLSocket | socket.socket, deadline: float):
        self.sock, self.deadline, self.left = sock, deadline, MAX_WIRE

    def readable(self) -> bool:
        return True

    def readinto(self, buffer) -> int:
        if not self.left:
            raise BrowseError("HTTP response exceeded the wire size limit.")
        # A peer sending a byte at a time cannot reset the entire page deadline.
        self.sock.settimeout(remaining(self.deadline))
        count = self.sock.recv_into(buffer, min(len(buffer), self.left))
        self.left -= count
        return count

    def makefile(self, mode: str) -> io.BufferedReader:
        return io.BufferedReader(self)


def _connect(destination: Target, deadline: float) -> ssl.SSLSocket:
    addresses = _addresses(destination.host, deadline)
    # Avoid proxy, client certificate, cookie and SSLKEYLOGFILE settings from the surrounding application.
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    context.load_default_certs()
    for ip in addresses[:4]:
        with socket.socket(socket.AF_INET if ip.version == 4 else socket.AF_INET6, socket.SOCK_STREAM) as raw:
            try:
                raw.settimeout(min(2.0, remaining(deadline)))
                raw.connect((str(ip), 443))
                raw.settimeout(remaining(deadline))
                return context.wrap_socket(raw, server_hostname=destination.host)
            except ssl.SSLError:
                raise BrowseError("TLS verification or handshake failed.") from None
            except OSError:
                continue
    raise BrowseError("Could not connect to the public destination.")


def _exchange(destination: Target, deadline: float) -> tuple[str, str | None, bytes] | str:
    try:
        with _connect(destination, deadline) as sock:
            sock.settimeout(remaining(deadline))
            request = (f"GET {destination.path} HTTP/1.1\r\nHost: {destination.authority}\r\n"
                       "User-Agent: FreeHand-Research/0.6\r\nAccept: text/html, application/xhtml+xml, text/plain\r\n"
                       "Accept-Encoding: identity\r\nConnection: close\r\n\r\n")
            sock.sendall(request.encode("ascii"))
            with http.client.HTTPResponse(_Wire(sock, deadline), method="GET") as response:
                response.begin()
                headers = response.headers
                if response.status in _REDIRECTS:
                    values = headers.get_all("Location", [])
                    if len(values) != 1:
                        raise BrowseError("Redirect has no unique destination.")
                    return values[0]
                if response.status != 200:
                    raise BrowseError(f"Page returned HTTP {response.status}.")
                mime = headers.get_content_type()
                if len(headers.get_all("Content-Type", [])) != 1 or mime not in _CONTENT_TYPES:
                    raise BrowseError("Expected an HTML or plain text page.")
                if headers.get_all("Content-Encoding", []) not in ([], ["identity"]):
                    raise BrowseError("Compressed pages are not supported.")
                transfer = headers.get_all("Transfer-Encoding", [])
                lengths = headers.get_all("Content-Length", [])
                if (transfer not in ([], ["chunked"]) or (transfer and lengths) or len(lengths) > 1
                        or (lengths and not re.fullmatch(r"[0-9]{1,12}", lengths[0]))):
                    raise BrowseError("Invalid HTTP response framing.")
                if lengths and int(lengths[0]) > MAX_BODY:
                    raise BrowseError("Page exceeded the byte limit.")
                body = response.read(MAX_BODY + 1)
                if len(body) > MAX_BODY:
                    raise BrowseError("Page exceeded the byte limit.")
                if lengths and len(body) != int(lengths[0]):
                    raise BrowseError("Page ended before the declared length.")
                return mime, headers.get_content_charset(), body
    except TimeoutError:
        raise BrowseError("Browsing time limit reached.") from None
    except (OSError, http.client.HTTPException, UnicodeError):
        raise BrowseError("Could not read the HTTPS response.") from None


def fetch(url: str, deadline: float, *, origin: str | None = None) -> tuple[str, str, str | None, bytes]:
    deadline = min(deadline, monotonic() + PAGE_SECONDS)
    current = target(url)
    seen = set()
    for hop in range(MAX_REDIRECTS + 1):
        remaining(deadline)
        if origin is not None and (current.host != origin or "?" in current.path):
            raise BrowseError("Crawl stopped a redirect outside its origin or to a query URL.")
        if current.url in seen:
            raise BrowseError("Redirect loop.")
        seen.add(current.url)
        result = _exchange(current, deadline)
        if not isinstance(result, str):
            return current.url, *result
        if hop < MAX_REDIRECTS:
            current = linked(current.url, result)
    raise BrowseError("Too many redirects.")
