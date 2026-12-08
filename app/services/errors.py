from collections.abc import Mapping
from typing import Any


class NotFound(Exception):
    def __init__(self, detail: str) -> None:
        super().__init__(detail)
        self.detail = detail


class Conflict(Exception):
    def __init__(self, detail: str) -> None:
        super().__init__(detail)
        self.detail = detail


class DependencyError(Exception):
    def __init__(
        self,
        dependency: str,
        reason: str | None = None,
        fields: Mapping[str, Any] | None = None,
    ) -> None:
        super().__init__(dependency)
        self.dependency = dependency
        self.reason = reason
        self.fields = dict(fields or {})


class DependencyUnavailable(DependencyError):
    pass


class WriteOutcomeUnknown(DependencyUnavailable):
    pass


class DependencyTimeout(DependencyError):
    pass


class DependencyFailed(DependencyError):
    pass
