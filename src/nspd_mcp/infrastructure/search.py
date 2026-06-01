"""Shared spatial-search helpers — cross-layer search logic.

Extracted from ``tools/spatial_tools.py`` so that both
``search_at_coordinates`` and ``search_in_polygon`` can use it
without cross-module imports from sibling tool modules.
"""

from __future__ import annotations

import logging

from nspd_mcp.layer_registry import resolve_layers

logger = logging.getLogger(__name__)

# ── Shared search helper ──────────────────────────────────────────────


async def search_across_layers(
    app: object,
    layer_names: list[str] | None,
    preferred: list[str],
    search_fn,
    limit: int,
    use_iterative: bool = False,
) -> tuple[list, bool]:
    """Execute a search across multiple NSPD layers with automatic fallback.

    When *layer_names* is provided, only those layers are searched.
    When it's ``None``, the function falls back to *preferred* layers.

    Args:
        app: The ``NspdContext`` instance.
        layer_names: Optional user-specified layer name list.
        preferred: Default layer list if *layer_names* is ``None``.
        search_fn: A callable that takes a layer definition and returns
            either a list of features or an async iterable (when
            *use_iterative* is ``True``).
        limit: Max number of features to return.
        use_iterative: If ``True``, *search_fn* is treated as an async
            generator and iterated with ``async for``.

    Returns:
        Tuple of (features_list, truncated) where truncated is True if
        the result was limited by *limit*.
    """
    layer_defs = resolve_layers(app.layers, layer_names)

    all_features: list = []

    if layer_defs:
        for layer_def in layer_defs:
            try:
                if use_iterative:
                    async for feat in search_fn(layer_def):
                        all_features.append(feat)
                        if len(all_features) >= limit:
                            break
                else:
                    feats = await search_fn(layer_def)
                    if feats:
                        all_features.extend(feats)
            except Exception:
                logger.debug("Layer %s failed, skipping", layer_def, exc_info=True)
                continue
            if len(all_features) >= limit:
                break

    truncated = len(all_features) >= limit
    return all_features[:limit], truncated
