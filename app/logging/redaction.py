import copy
import hashlib
import hmac
import json
import logging
import re
from collections.abc import Mapping, Set
from typing import Any, Literal, get_args

from pydantic import SecretStr

from app.logging.setup import RESERVED_ATTRS

Strategy = Literal["mask", "redact", "hash"]
STRATEGIES: tuple[Strategy, ...] = get_args(Strategy)
ALWAYS_REDACTED = frozenset({"x_api_key", "api_key", "api_keys"})
REDACTED = "[REDACTED]"
UNREDACTABLE = "Log record could not be redacted"

EMAIL = re.compile(
    r"\b([A-Za-z0-9._%+-])[A-Za-z0-9._%+-]*@([A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,})\b"
)
IBAN = re.compile(r"\b[A-Z]{2}\d{2}(?: ?[A-Z0-9]){11,30}\b")
PHONE = re.compile(r"(?<![\w+/.:-])(?:\+|\b)\d(?:[ /()-]{0,2}\d){8,14}(?![\w/-]|[.:]\d)")
TRACEBACKS = logging.Formatter()


def field_key(name: str) -> str:
    return name.strip().lower().replace("-", "_")


def scrub(text: str) -> str:
    text = EMAIL.sub(r"\1***@\2", text)
    return PHONE.sub(REDACTED, IBAN.sub(REDACTED, text))


class RedactionFilter(logging.Filter):
    def __init__(self, fields: Mapping[str, Strategy], hmac_key: SecretStr | None) -> None:
        super().__init__()
        if "hash" in fields.values() and hmac_key is None:
            raise ValueError("the hash strategy needs an HMAC key")
        self.fields = {field_key(name): strategy for name, strategy in fields.items()}
        self.hmac_key = hmac_key.get_secret_value().encode() if hmac_key else b""

    def filter(self, record: logging.LogRecord) -> logging.LogRecord:
        try:
            return self.redacted(record)
        except Exception:
            return self.unredactable(record)

    def redacted(self, record: logging.LogRecord) -> logging.LogRecord:
        clean = copy.copy(record)
        clean.msg, clean.args = scrub(record.getMessage()), ()
        if record.exc_info:
            clean.exc_text = scrub(TRACEBACKS.formatException(record.exc_info))
        elif record.exc_text:
            clean.exc_text = scrub(record.exc_text)
        clean.exc_info = None
        if record.stack_info:
            clean.stack_info = scrub(record.stack_info)
        vars(clean).update(self.walk(context(record)))
        return clean

    def walk(self, value: Any) -> Any:
        if isinstance(value, Mapping):
            return {key: self.field(str(key), item) for key, item in value.items()}
        if isinstance(value, list | tuple | Set):
            return [self.walk(item) for item in value]
        return value

    def field(self, name: str, value: Any) -> Any:
        key = field_key(name)
        strategy = "redact" if key in ALWAYS_REDACTED else self.fields.get(key)
        return self.walk(value) if strategy is None else self.apply(strategy, value)

    def apply(self, strategy: Strategy, value: Any) -> str:
        if strategy == "hash":
            text = (
                value if isinstance(value, str) else json.dumps(value, default=str, sort_keys=True)
            )
            digest = hmac.new(self.hmac_key, text.encode(), hashlib.sha256).hexdigest()
            return f"hmac-sha256:{digest}"
        if strategy == "mask" and isinstance(value, str) and (email := EMAIL.fullmatch(value)):
            return f"{email[1]}***@{email[2]}"
        return REDACTED

    def unredactable(self, record: logging.LogRecord) -> logging.LogRecord:
        clean = copy.copy(record)
        for name in context(record):
            delattr(clean, name)
        clean.msg, clean.args = UNREDACTABLE, ()
        clean.exc_info, clean.exc_text, clean.stack_info = None, None, None
        return clean


def context(record: logging.LogRecord) -> dict[str, Any]:
    return {name: value for name, value in vars(record).items() if name not in RESERVED_ATTRS}
