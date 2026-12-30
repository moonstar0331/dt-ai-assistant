"""Read the standard ``{code, data}`` reply of a platform API within a size and a time limit."""

from http.client import HTTPException
import json
from queue import Empty, Queue
from threading import Event, Thread
from urllib.error import HTTPError, URLError

from app.retrieval.card_format import unique_object

CHUNK_BYTES = 64 * 1024


class ToolError(Exception):
    def __init__(self, code):
        super().__init__(code)
        self.code = code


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
