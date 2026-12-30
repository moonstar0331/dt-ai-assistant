"""Read the standard ``{code, data}`` reply of a platform API within a size and a time limit."""

from dataclasses import dataclass
from http.client import HTTPException
import json
from queue import Empty, Queue
from threading import Event, Thread
from typing import Callable
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit

from app.retrieval.card_format import unique_object

CHUNK_BYTES = 64 * 1024
LOOPBACK_HOSTS = frozenset(("localhost", "127.0.0.1", "::1"))


class ToolError(Exception):
    def __init__(self, code):
        super().__init__(code)
        self.code = code


@dataclass(frozen=True)
class Adapter:
    """``reduce(data)`` checks a reply and keeps what is needed; ``answer(reduced, arguments)`` makes the figures.

    Only the reduced reply may be cached, so ``reduce`` never sees the arguments. ``filters_city`` marks an adapter
    that picks the rows of the asked city itself, for an API that returns every city.
    """

    answer: Callable
    reduce: Callable = lambda data: data
    filters_city: bool = False


def same_platform(url, auth_url, path):
    """Whether ``url`` ends with ``path`` and may receive the session cookie of the authentication service."""
    parsed, auth = urlsplit(url), urlsplit(auth_url)

    def origin(parts):
        return parts.scheme, parts.hostname, parts.port or (443 if parts.scheme == "https" else 80)

    # A local setup serves the auth gateway and the partner backends on different ports of this machine. The session
    # cookie then still never leaves the host, so loopback-to-loopback may differ in port (not in scheme).
    both_loopback = parsed.hostname in LOOPBACK_HOSTS and auth.hostname in LOOPBACK_HOSTS
    return (parsed.scheme in {"http", "https"} and bool(parsed.hostname) and parsed.username is None
            and not parsed.query and not parsed.fragment and "\\" not in parsed.path and parsed.path.endswith(path)
            and (origin(parsed) == origin(auth) or (both_loopback and parsed.scheme == auth.scheme)))


def fetch_data(opener, request, *, max_bytes, timeout):
    """Return ``data``, or raise ``ToolError`` (``forbidden``/``unavailable``) or ``TimeoutError`` within ``timeout``.

    A socket timeout restarts on every read, so a server that sends its headers or body bit by bit could hold the
    caller far longer. The read therefore runs on its own thread and the caller waits for the total time only.
    """
    if timeout <= 0:
        raise TimeoutError
    replies, abandoned = Queue(), Event()

    def work():
        try:
            replies.put((_read(opener, request, max_bytes, timeout, abandoned), None))
        except Exception as error:
            replies.put((None, error))

    Thread(target=work, daemon=True).start()
    try:
        value, error = replies.get(timeout=timeout)
    except Empty:
        abandoned.set()  # the reader closes its connection at the next chunk or socket timeout
        raise TimeoutError from None
    if error is not None:
        raise error
    return value


def _read(opener, request, max_bytes, timeout, abandoned):
    chunks, size = [], 0
    try:
        with opener.open(request, timeout=timeout) as response:
            while chunk := response.read1(min(CHUNK_BYTES, max_bytes + 1 - size)):
                size += len(chunk)
                if size > max_bytes:
                    raise ToolError("unavailable")
                if abandoned.is_set():
                    raise TimeoutError
                chunks.append(chunk)
        result = json.loads(b"".join(chunks), object_pairs_hook=unique_object)
    except HTTPError as error:
        error.close()
        raise ToolError("forbidden" if error.code in (401, 403) else "unavailable") from None
    except TimeoutError:
        raise TimeoutError from None
    except URLError as error:
        if isinstance(error.reason, TimeoutError):
            raise TimeoutError from None
        raise ToolError("unavailable") from None
    except (OSError, HTTPException, ValueError, RecursionError):
        raise ToolError("unavailable") from None
    if not isinstance(result, dict):
        raise ToolError("unavailable")
    if result.get("code") in (401, 403):
        raise ToolError("forbidden")
    if result.get("code") != 200:
        raise ToolError("unavailable")
    return result.get("data")
