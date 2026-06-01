"""nspd://layers resource — list all available NSPD layers."""

from __future__ import annotations

from fastmcp import FastMCP

from nspd_mcp.infrastructure.helpers import get_context
from nspd_mcp.infrastructure.results import ok


async def layers_resource_impl() -> str:
    """List all available NSPD layers."""
    app = get_context()
    layers = []

    for title, cls in app.layers.items():
        meta = getattr(cls, "layer_meta", None)
        layer_info = {
            "title": title,
            "layer_id": getattr(meta, "layer_id", None) if meta else None,
            "category_id": getattr(meta, "category_id", None) if meta else None,
            "layer_name": getattr(meta, "layer_name", None) if meta else None,
        }
        layers.append(layer_info)

    return ok(
        {
            "layers": sorted(layers, key=lambda x: x["title"] or ""),
            "total_count": len(layers),
        }
    )


def register(server: FastMCP) -> None:
    """Register the layers resource with the server."""
    server.resource(
        uri="nspd://layers",
        name="Available NSPD Layers",
        description="Complete list of all NSPD data layers with names and identifiers.",
        mime_type="application/json",
    )(layers_resource_impl)
