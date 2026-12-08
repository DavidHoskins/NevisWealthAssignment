import logging
import re
import time
import uuid

from starlette.datastructures import Headers, MutableHeaders
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.api.errors import TITLES, problem_response
from app.logging.setup import REQUEST_ID

HEADER = "X-Request-ID"
VALID_ID = re.compile(r"[A-Za-z0-9_-]{1,64}")
QUIET_PATHS = frozenset({"/health"})
logger = logging.getLogger(__name__)


def request_id(scope: Scope) -> str:
    incoming = Headers(scope=scope).get(HEADER)
    return incoming if incoming and VALID_ID.fullmatch(incoming) else str(uuid.uuid4())


class ContentLengthLimitMiddleware:
    def __init__(self, app: ASGIApp, max_bytes: int) -> None:
        self.app = app
        self.max_bytes = max_bytes

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] == "http":
            length = Headers(scope=scope).get("content-length", "").lstrip("0")
            if (
                length.isascii()
                and length.isdigit()
                and (len(length) > len(str(self.max_bytes)) or int(length) > self.max_bytes)
            ):
                await problem_response(413, TITLES[413])(scope, receive, send)
                return
        await self.app(scope, receive, send)


class RequestIdMiddleware:
    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        value = request_id(scope)
        token = REQUEST_ID.set(value)
        status = None
        start = time.perf_counter()

        async def send_with_id(message: Message) -> None:
            nonlocal status
            if message["type"] == "http.response.start":
                status = message["status"]
                MutableHeaders(scope=message)[HEADER] = value
            await send(message)

        try:
            await self.app(scope, receive, send_with_id)
        except Exception:
            if status is None:
                raise
            logger.exception("Unhandled error")
        finally:
            quiet = scope["path"] in QUIET_PATHS and status == 200
            logger.log(
                logging.DEBUG if quiet else logging.INFO,
                "Request handled",
                extra={
                    "method": scope["method"],
                    "path": scope["path"],
                    "status": status,
                    "duration_ms": round((time.perf_counter() - start) * 1000, 2),
                },
            )
            REQUEST_ID.reset(token)
