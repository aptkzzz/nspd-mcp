"""Result builder helpers.

Every tool and resource in this project builds JSON responses with the same
patterns: success with items, empty results, error payloads. This module
provides a single source of truth for all of them.

Usage:
    from nspd_mcp.infrastructure.results import ok, empty, fail, json

    # Success with data
    return ok({"found": True, "feature": {...}})

    # Empty result (NotFound = not an error)
    return empty({"query": "...", "query_type": "text"})

    # Error from exception
    try:
        ...
    except Exception as exc:
        return fail(exc, not_found_payload={"items": [], "total_found": 0, ...})
"""

from __future__ import annotations

import json as _json

from nspd_mcp.errors import format_error, make_error_response
from nspd_mcp.infrastructure.helpers import cached_at


def json(obj: dict, **overrides: object) -> str:
    """Serialize a dict to a JSON string with standard settings.

    All tools use the same serialization. This eliminates 20+ identical
    ``json.dumps(result, ensure_ascii=False, default=str)`` calls across
    the codebase.

    Args:
        obj: The dict to serialize.
        **overrides: Extra keys to merge into *obj* before serializing.
            Typically ``cached_at=cached_at()``.

    Returns:
        A JSON string with ``ensure_ascii=False, default=str``.
    """
    if overrides:
        obj = {**obj, **overrides}
    return _json.dumps(obj, ensure_ascii=False, default=str)


def ok(result: dict, **extra: object) -> str:
    """Build a standard success JSON response.

    Adds ``cached_at`` if not already present.

    Args:
        result: The result payload dict.
        **extra: Extra fields merged into result.

    Returns:
        JSON string.
    """
    if "cached_at" not in result and "cached_at" not in extra:
        extra["cached_at"] = cached_at()
    return json(result, **extra)


def empty(query_info: dict, **extra: object) -> str:
    """Build an empty-search-result JSON response.

    ``format_error()`` returns ``None`` for NotFound — that is *not*
    an error, it means "nothing found." This helper builds the standard
    empty payload with ``items=[], total_found=0`` so every tool doesn't
    have to duplicate it.

    Delegates to ``ok()`` for consistent handling of ``cached_at``.

    Args:
        query_info: Dict describing the query (e.g. ``{"query": "...", "query_type": "text"}``).
        **extra: Extra fields (e.g. ``layer_counts={}``, ``partial=False``).

    Returns:
        JSON string with empty items array.
    """
    return ok(
        {
            "items": [],
            "total_found": 0,
            "layer_counts": {},
            **query_info,
            **extra,
        }
    )


def fail(exc: Exception, not_found_payload: dict | None = None) -> str:
    """Build an error JSON response from a pynspd exception.

    If the exception is ``NotFound`` (maps to ``None`` in the error map),
    returns an empty result via ``empty()`` — *not* an error response.

    This eliminates the 6+ copies of::

        error = format_error(exc)
        if error is None:
            return json.dumps({"items": [], ...}, ...)
        code, title, details = error
        return json.dumps(make_error_response(code, title, details), ...)

    Args:
        exc: The caught exception.
        not_found_payload: Payload merged into the empty-result response
            when ``format_error`` returns ``None`` (NotFound).
            Only used for the NotFound path — real errors produce a
            standard error dict instead. If not provided, uses ``{}``.

    Returns:
        JSON string — either a success-like empty result or an error payload.
    """
    mapped = format_error(exc)
    if mapped is None:
        # NotFound — not an error, just empty
        return empty(not_found_payload or {})
    code, title, details = mapped
    return json(make_error_response(code, title, details))
