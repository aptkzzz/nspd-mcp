"""nspd://health resource — operational health endpoint.

Provides agents with a URI-addressable health check resource.
"""

from __future__ import annotations

from fastmcp import FastMCP

from nspd_mcp import __version__ as nspd_version
from nspd_mcp.infrastructure.helpers import get_context
from nspd_mcp.infrastructure.results import json as _json


async def health_resource_impl() -> str:
    """Get server and NSPD API health status."""
    app = get_context()

    health_info = {
        "status": "healthy",
        "version": nspd_version,
        "startup_time": app.startup_time,
        "layers_loaded": len(app.layers),
    }

    return _json(health_info)


def register(server: FastMCP) -> None:
    """Register the health resource with the server."""
    server.resource(
        uri="nspd://health",
        name="Server Health",
        description=(
            "Get current server health status and layer count. Use this to check if the "
            "server is operating normally before making queries."
        ),
        mime_type="application/json",
    )(health_resource_impl)
