"""NSPD MCP server resources.

register_all(server) is called by server.py to register all resources.
"""

from __future__ import annotations

from fastmcp import FastMCP


def register_resources(server: FastMCP) -> None:
    """Register all resource handlers with the FastMCP server."""
    from nspd_mcp.resources.feature import register as register_feature
    from nspd_mcp.resources.health import register as register_health
    from nspd_mcp.resources.layers import register as register_layers

    register_layers(server)
    register_feature(server)
    register_health(server)
