"""NSPD MCP server tools.

register_all(server) is called by server.py to register all tools.
"""

from __future__ import annotations

from fastmcp import FastMCP


def register_tools(server: FastMCP) -> None:
    """Register all tool handlers with the FastMCP server."""
    from nspd_mcp.tools.feature_tools import register as register_feature
    from nspd_mcp.tools.operations import register as register_operations
    from nspd_mcp.tools.polygon_tools import register as register_polygon
    from nspd_mcp.tools.search_objects import register as register_search
    from nspd_mcp.tools.spatial_tools import register as register_spatial

    register_search(server)
    register_feature(server)
    register_spatial(server)
    register_polygon(server)
    register_operations(server)
