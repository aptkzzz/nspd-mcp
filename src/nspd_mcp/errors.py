"""Error mapping from pynspd exceptions to MCP-compatible error responses."""

from __future__ import annotations

import logging
from typing import Callable

from pynspd import errors as pynspd_errors

logger = logging.getLogger(__name__)

ErrorEntry = tuple[int, str, Callable[[Exception], str]]

ERROR_MAP: dict[type[Exception], ErrorEntry | None] = {
    pynspd_errors.UnknownLayer: (
        -32602,
        "Unknown layer",
        lambda e: f"Unknown layer: {e}. Use `nspd://layers` resource to list available layers.",
    ),
    pynspd_errors.AmbiguousSearchError: (
        -32602,
        "Ambiguous search query",
        lambda e: (
            f"Search query is ambiguous: {e}. Try narrowing by specifying a layer or using a more specific cadastral number."
        ),
    ),
    pynspd_errors.TooBigContour: (
        -32602,
        "Search area too large",
        lambda e: (
            f"The specified search area is too large for the NSPD API. Maximum is approximately 2 km². Error: {e}"
        ),
    ),
    pynspd_errors.BlockedIP: (
        -32001,
        "IP address blocked",
        lambda e: (
            f"Your IP address has been blocked by the NSPD server. This may be due to rate limiting. Try again later or configure a proxy via the PYNSPD_PROXY environment variable. Error: {e}"
        ),
    ),
    pynspd_errors.TooManyRequests: (
        -32000,
        "Rate limited",
        lambda e: (
            f"Too many requests to the NSPD API. The server will automatically retry. If this persists, reduce query frequency. Error: {e}"
        ),
    ),
    pynspd_errors.PynspdServerError: (
        -32603,
        "NSPD server error",
        lambda e: (
            f"The NSPD server returned an error. This is usually temporary — try again later. Error: {e}"
        ),
    ),
    pynspd_errors.NotFound: None,
    # NotFound is not an error — it means "no results", return empty list
}

# Catch-all for unexpected exceptions (NetworkError, Timeout, RuntimeError, etc.)
# These should NEVER return None — they are real errors, not empty results.
_UNEXPECTED_ERROR = (
    -32603,
    "Internal error",
    lambda e: f"An unexpected error occurred: {e}",
)

MCP_CODE_MESSAGE: dict[int, str] = {
    -32602: "Invalid parameters — check your query and try again.",
    -32001: "Access denied by NSPD server.",
    -32000: "Rate limited by NSPD server.",
    -32603: "Internal server error.",
}


def format_error(exc: Exception) -> tuple[int, str, str] | None:
    """Map a pynspd exception to an MCP error tuple.

    Args:
        exc: The exception to map.

    Returns:
        Tuple of (mcp_error_code, error_title, error_details) or None if
        the exception should be treated as an empty result (not an error).
    """
    for exc_type, entry in ERROR_MAP.items():
        if isinstance(exc, exc_type):
            if entry is None:
                return None  # Not an error — empty result (NotFound)
            code, title, formatter = entry
            return (code, title, formatter(exc))

    # Catch-all for unexpected exceptions (ConnectionError, TimeoutError,
    # RateLimited, etc.). These are REAL errors and
    # must NOT return None — None means "empty result, everything is fine".
    code, title, formatter = _UNEXPECTED_ERROR
    return (code, title, formatter(exc))


def make_error_response(code: int, title: str, details: str) -> dict:
    """Build a structured MCP error response dict.

    Produces a dict with these keys (all natively JSON-serializable):
    - ``error`` (bool, always True)
    - ``code`` (int, JSON-RPC error code)
    - ``title`` (str, short error name)
    - ``details`` (str, human-readable explanation)
    - ``message`` (str, user-facing guidance for known codes)
    - ``suggestion`` (str, actionable recovery hint — may be empty for unknown codes)

    Returns a dict suitable for JSON serialization as an MCP error response.
    """
    user_message = MCP_CODE_MESSAGE.get(code, "An unexpected error occurred.")
    return {
        "error": True,
        "code": code,
        "title": title,
        "details": details,
        "message": user_message,
        "suggestion": _suggestion_for_code(code),
    }


def _suggestion_for_code(code: int) -> str:
    suggestions = {
        -32602: "Check parameter values and retry. Use `nspd://layers` to see available layers.",
        -32001: "Wait a few minutes, or configure a different proxy via PYNSPD_PROXY.",
        -32000: "Wait a moment and retry.",
        -32603: "This is a temporary NSPD issue. Try again later.",
    }
    return suggestions.get(code, "Retry the request, or try a different query.")
