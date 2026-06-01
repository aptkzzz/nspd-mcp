"""Shared helper functions for tools and resources."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from nspd_mcp.infrastructure.context import NspdContext


# Module-level override for testing (bypasses lifespan requirement)
_test_context: "NspdContext | None" = None


def get_context() -> "NspdContext":
    """Get the current server lifespan context.

    Raises RuntimeError if called before lifespan has started or after it ended.

    FastMCP v3 stores the lifespan yielded value in `server._lifespan_result`.
    The old `server.state.lifespan_context` pattern is used by FastMCP v2.
    We check both for compatibility.

    For unit tests, set `_test_context` to bypass lifespan requirements.
    """
    # Allow tests to bypass lifespan
    if _test_context is not None:
        return _test_context

    from nspd_mcp.server import server

    # FastMCP v3: lifespan result stored directly
    ctx = getattr(server, "_lifespan_result", None)
    if ctx is not None:
        return ctx

    # FastMCP v2 fallback: state.lifespan_context
    server_state = getattr(server, "state", None)
    if server_state is not None:
        ctx = getattr(server_state, "lifespan_context", None)
        if ctx is not None:
            return ctx

    raise RuntimeError(
        "Server lifespan not yet active — tools cannot be used. "
        "This may happen during startup or after shutdown."
    )


def set_test_context(ctx: "NspdContext | None") -> None:
    """Set a test context override (bypasses lifespan).

    Pass None to restore normal lifespan-based behavior.
    """
    global _test_context
    _test_context = ctx


def cached_at() -> str:
    """Return the current UTC timestamp as ISO 8601 string."""
    return datetime.now(timezone.utc).isoformat()
