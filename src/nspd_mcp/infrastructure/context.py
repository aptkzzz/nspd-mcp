"""Application context for the NSPD MCP server.

Injected into every tool via FastMCP lifespan.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

from nspd_mcp.settings import Settings

logger = logging.getLogger("nspd-mcp.context")

_AsyncNspd = None


def _get_client_class():
    global _AsyncNspd
    if _AsyncNspd is None:
        from pynspd import AsyncNspd

        _AsyncNspd = AsyncNspd
    return _AsyncNspd


@dataclass
class NspdContext:
    """Application context injected into every tool via FastMCP lifespan."""

    client: Any  # AsyncNspd
    layers: dict[str, Any]
    settings: Settings
    cache_storage: Any  # AsyncFileStorage
    startup_time: str = ""

    def __post_init__(self) -> None:
        self.startup_time = datetime.now(timezone.utc).isoformat()

    @classmethod
    def from_settings(cls, settings: Settings) -> "NspdContext":
        """Create a context from settings, initializing client and storage."""
        from pathlib import Path as _Path

        from hishel import AsyncFileStorage as _AsyncFileStorage

        AsyncNspd = _get_client_class()

        cache_path = _Path(settings.cache_path)
        cache_path.mkdir(parents=True, exist_ok=True)

        # Create cache storage with TTL and stale fallback support.
        # When the NSPD API is unreachable, hishel will serve stale data
        # up to stale_cache_ttl seconds old.
        storage = _AsyncFileStorage(
            base_path=cache_path,
            ttl=settings.cache_ttl,
        )

        client = AsyncNspd(
            client_timeout=settings.client_timeout,
            client_retries=settings.client_retries,
            cache_storage=storage,
            client_proxy=settings.proxy,
        )

        from nspd_mcp.layer_registry import build_layer_registry

        layer_registry = build_layer_registry()

        return cls(
            client=client,
            layers=layer_registry,
            settings=settings,
            cache_storage=storage,
        )

    async def close(self) -> None:
        """Clean up resources: close client and cache storage."""
        await self.client.close()
        try:
            if hasattr(self.cache_storage, "aclose"):
                await self.cache_storage.aclose()
        except Exception as exc:
            logger.warning("Cache cleanup failed: %s", exc)
