"""search_objects tool — search NSPD by cadastral number or text query."""

from __future__ import annotations

from collections import defaultdict

from fastmcp import FastMCP
from pynspd.map_types.enums import ThemeId

from nspd_mcp.errors import make_error_response
from nspd_mcp.infrastructure.feature_extractor import extract_feature
from nspd_mcp.infrastructure.helpers import get_context
from nspd_mcp.infrastructure.results import empty, fail, ok
from nspd_mcp.infrastructure.results import json as _json
from nspd_mcp.layer_registry import resolve_layers
from nspd_mcp.types import CADASTRAL_RE


async def search_objects_impl(
    query: str,
    query_type: str | None = None,
    layer_names: list[str] | None = None,
    human_readable: bool = True,
    limit: int = 20,
) -> str:
    """Search NSPD for real estate objects."""
    app = get_context()
    client = app.client

    if not query or not query.strip():
        return _json(make_error_response(-32602, "Empty query", "Search query cannot be empty."))

    # Auto-detect query type
    if query_type is None or query_type == "auto":
        query_type = "cadastral" if CADASTRAL_RE.match(query.strip()) else "text"

    try:
        if query_type == "cadastral":
            layer_defs = resolve_layers(app.layers, layer_names)
            if layer_defs:
                features = await client.search_in_layers(query, *layer_defs)
            else:
                features = await client.search(query, ThemeId.REAL_ESTATE_OBJECTS)
        else:
            features = await client.search(query, ThemeId.REAL_ESTATE_OBJECTS)
    except Exception as exc:
        return fail(
            exc,
            not_found_payload={
                "query": query,
                "query_type": query_type,
                "items": [],
                "total_found": 0,
                "layer_counts": {},
                "partial": False,
            },
        )

    if not features:
        return empty({"query": query, "query_type": query_type, "partial": False})

    items = []
    layer_counts: dict[str, int] = defaultdict(int)

    for feat in features[:limit]:
        item = extract_feature(feat, human_readable=human_readable)
        items.append(item)
        layer_counts[item["layer_name"]] += 1

    return ok(
        {
            "items": items,
            "total_found": len(features),
            "layer_counts": dict(layer_counts),
            "query": query,
            "query_type": query_type,
            "partial": len(features) > limit,
        }
    )


def register(server: FastMCP) -> None:
    """Register search_objects tool with the server."""
    server.tool(
        name="search_objects",
        description=(
            "Search for real estate objects by cadastral number or text query. "
            "Returns matching features with key properties."
            "\n\n"
            "WHEN TO USE:"
            "\n- Cadastral number (XX:XX:XXXXXX:XXXX) → use query_type='cadastral'"
            "\n- You have an address or description → use query_type='text'"
            "\n- Not sure → query_type='auto' (default) — auto-detects cadastral pattern"
            "\n\n"
            "HOW IT WORKS:"
            "\n- Cadastral searches target real estate layers (land plots, buildings, etc.)"
            "\n- Text searches scan the NSPD catalog for matching records"
            "\n- Specify layer_names to narrow results to specific layers"
            "\n\n"
            "RETURNS: JSON with items[], total_found, layer_counts, query, query_type"
            "\nEmpty items = nothing found — try a different query or broader search."
        ),
    )(search_objects_impl)
