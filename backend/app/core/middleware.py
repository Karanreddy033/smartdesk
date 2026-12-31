"""ASGI middleware that stops oversized requests before they are buffered."""

from starlette.exceptions import HTTPException
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.core.errors import error_response, file_too_large_message

# Room for the multipart boundaries and headers that surround the file itself.
MULTIPART_OVERHEAD_BYTES = 64 * 1024

# How much of a refused body to read and throw away before answering.
MAX_DISCARDED_BYTES = 50 * 1024 * 1024


class RequestSizeLimitMiddleware:
    """Reject request bodies larger than one upload.

    FastAPI parses the whole multipart body before a route runs, so checking the
    size only inside the route would receive a huge request in full first. A
    declared ``Content-Length`` is checked up front; because that header can be
    absent or wrong, the bytes that actually arrive are counted as well.

    Answering while the client is still sending makes the server close the
    connection, and browsers and proxies then report a network failure instead of
    the error message. The rest of a refused body is therefore read and thrown
    away first, up to ``MAX_DISCARDED_BYTES``.

    FastAPI's own ``max_body_size`` option is not used because it answers in plain
    text, and every SmartDesk error must have the same JSON shape.
    """

    def __init__(self, app: ASGIApp, max_upload_bytes: int) -> None:
        self.app = app
        self.max_body_bytes = max_upload_bytes + MULTIPART_OVERHEAD_BYTES
        self.message = file_too_large_message(max_upload_bytes)

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        declared = dict(scope["headers"]).get(b"content-length", b"")
        if declared.isdigit() and int(declared) > self.max_body_bytes:
            if int(declared) <= MAX_DISCARDED_BYTES:
                await _discard_body(receive)
            response = error_response(413, "file_too_large", self.message)
            await response(scope, receive, send)
            return

        received = 0

        async def limited_receive() -> Message:
            nonlocal received
            message = await receive()
            if message["type"] == "http.request":
                received += len(message.get("body", b""))
                if received > self.max_body_bytes:
                    if message.get("more_body", False):
                        await _discard_body(receive)
                    raise HTTPException(413, self.message)
            return message

        await self.app(scope, limited_receive, send)


async def _discard_body(receive: Receive) -> None:
    discarded = 0
    while discarded < MAX_DISCARDED_BYTES:
        message = await receive()
        discarded += len(message.get("body", b""))
        if not message.get("more_body", False):  # the end, or the client disconnected
            return
