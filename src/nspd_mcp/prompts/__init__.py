"""NSPD MCP server prompts.

Prompt templates guide LLM agents toward better outputs by providing
structured analysis workflows for common NSPD-related tasks.

Two prompts are provided:
- `analyze_land_plot` — deep-dive analysis of a single property
- `compare_properties` — side-by-side comparison of multiple properties
"""

from __future__ import annotations

from fastmcp import FastMCP


def register_prompts(server: FastMCP) -> None:
    """Register all prompt templates with the FastMCP server."""
    from nspd_mcp.prompts.analyze_land_plot import register as register_analyze
    from nspd_mcp.prompts.compare_properties import register as register_compare

    register_analyze(server)
    register_compare(server)
