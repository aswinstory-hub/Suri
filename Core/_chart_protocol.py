"""Pickle-safe messages shared by the Chart parent and its Qt child process."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True, slots=True)
class ChartCommand:
    """A single ordered request sent to the chart process."""

    request_id: int
    action: str
    payload: Any = None


@dataclass(frozen=True, slots=True)
class ChartResponse:
    """A startup notice, command acknowledgement, or child-process error."""

    request_id: int | None
    kind: str
    ok: bool = True
    result: Any = None
    error_type: str | None = None
    error_message: str | None = None


class ChartError(RuntimeError):
    """Base exception for chart lifecycle and IPC failures."""


class ChartStartupError(ChartError):
    """Raised when the child process cannot initialize its Qt window."""


class ChartProcessError(ChartError):
    """Raised when the chart child exits or cannot be reached."""


class ChartCommandError(ChartError):
    """Raised when the child rejects a chart command."""


class ChartCommandTimeout(ChartError):
    """Raised when the child does not acknowledge a command in time."""
