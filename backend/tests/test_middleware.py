"""The request size limit, driven directly so that body delivery can be controlled."""

import asyncio
import json

import pytest
from starlette.exceptions import HTTPException
from starlette.requests import Request
from starlette.responses import Response
from starlette.types import Message, Receive, Scope, Send

from app.core import middleware
from app.core.middleware import MULTIPART_OVERHEAD_BYTES, RequestSizeLimitMiddleware

CHUNK = b"x" * 10_000
LIMIT = MULTIPART_OVERHEAD_BYTES + 20_000


async def read_everything(scope: Scope, receive: Receive, send: Send) -> None:
    body = await Request(scope, receive).body()
    await Response(str(len(body)))(scope, receive, send)


def post(chunks: int, declared_length: int | None) -> tuple[list[Message], int]:
    """Send a body in chunks. Return the response and how many chunks were left unread."""
    pending = [
        {"type": "http.request", "body": CHUNK, "more_body": index < chunks - 1}
        for index in range(chunks)
    ]
    sent: list[Message] = []

    async def receive() -> Message:
        return pending.pop(0)

    async def send(message: Message) -> None:
        sent.append(message)

    headers = []
    if declared_length is not None:
        headers.append((b"content-length", str(declared_length).encode()))
    scope = {"type": "http", "method": "POST", "path": "/", "headers": headers}
    app = RequestSizeLimitMiddleware(read_everything, max_upload_bytes=20_000)
    asyncio.run(app(scope, receive, send))
    return sent, len(pending)


def test_small_body_passes_through() -> None:
    sent, unread = post(chunks=3, declared_length=30_000)

    assert sent[0]["status"] == 200
    assert sent[1]["body"] == b"30000"
    assert unread == 0


def test_refused_body_is_read_to_the_end_before_answering() -> None:
    sent, unread = post(chunks=20, declared_length=200_000)

    assert sent[0]["status"] == 413
    assert json.loads(sent[1]["body"])["error"]["code"] == "file_too_large"
    assert unread == 0


def test_huge_body_is_refused_without_reading_it(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(middleware, "MAX_DISCARDED_BYTES", LIMIT + 1)

    sent, unread = post(chunks=20, declared_length=200_000)

    assert sent[0]["status"] == 413
    assert unread == 20


@pytest.mark.parametrize("declared_length", [None, 100], ids=["not declared", "understated"])
def test_bytes_are_counted_when_the_declared_length_is_unreliable(
    declared_length: int | None,
) -> None:
    # The application's error handler turns this exception into the JSON response.
    with pytest.raises(HTTPException) as error:
        post(chunks=20, declared_length=declared_length)

    assert error.value.status_code == 413
