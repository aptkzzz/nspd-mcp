"""Search in polygon tool — iterative spatial search across NSPD layers."""

from __future__ import annotations

from collections import defaultdict

from fastmcp import FastMCP

from nspd_mcp.errors import make_error_response
from nspd_mcp.infrastructure.feature_extractor import extract_feature
from nspd_mcp.infrastructure.helpers import get_context
from nspd_mcp.infrastructure.results import fail, ok
from nspd_mcp.infrastructure.results import json as _json
from nspd_mcp.infrastructure.search import search_across_layers
from nspd_mcp.layer_registry import POLYGON_PREFERRED_LAYERS, resolve_layers
from nspd_mcp.types import IterativeLimits

MAX_AREA_DEG2 = 0.0002


def _validate_polygon(geojson_polygon: dict, use_iterative: bool) -> tuple:
    """Validate GeoJSON polygon geometry. Returns (geom, area_km2, error_json)."""
    from shapely import area as shapely_area
    from shapely.geometry import MultiPolygon, Polygon, shape

    try:
        geom = shape(geojson_polygon)
    except Exception as exc:
        return (
            None,
            0,
            _json(
                make_error_response(
                    -32602,
                    "Invalid GeoJSON",
                    f"Could not parse GeoJSON geometry: {exc}.",
                )
            ),
        )

    if not isinstance(geom, (Polygon, MultiPolygon)):
        return (
            None,
            0,
            _json(
                make_error_response(
                    -32602,
                    "Invalid geometry type",
                    f"Expected Polygon or MultiPolygon, got {type(geom).__name__}.",
                )
            ),
        )

    area_deg2 = shapely_area(geom)
    area_km2 = round(area_deg2 * 12300, 2)

    if area_deg2 > MAX_AREA_DEG2 and not use_iterative:
        return (
            None,
            area_km2,
            _json(
                make_error_response(
                    -32602,
                    "Search area too large",
                    f"The polygon area (~{area_km2} km² estimate) exceeds the ~2 km² limit.",
                )
            ),
        )

    return (geom, area_km2, None)


async def _run_iterative_search(app, geom, layer_names, limit):
    """Run iterative polygon search across layers."""
    features = []
    max_calls = app.settings.iterative_max_calls
    features_returned = 0
    truncated = False

    layer_defs = resolve_layers(app.layers, layer_names)
    preferred = POLYGON_PREFERRED_LAYERS if layer_defs is None else None
    target_defs = layer_defs or [app.layers[t] for t in preferred if t in app.layers]

    for layer_def in target_defs:
        try:
            async for feat in app.client.search_in_contour_iter(geom, layer_def):
                features.append(feat)
                features_returned += 1
                if len(features) >= limit:
                    truncated = True
                    break
                if features_returned >= max_calls:
                    truncated = True
                    break
        except Exception:
            continue
        if len(features) >= limit or truncated:
            break
    return features, features_returned, truncated


async def search_in_polygon_impl(
    geojson_polygon: dict,
    layer_names: list[str] | None = None,
    human_readable: bool = True,
    limit: int = 50,
    use_iterative: bool = True,
) -> str:
    """Search for real estate objects within a polygon area."""
    app = get_context()
    geom, area_km2, error = _validate_polygon(geojson_polygon, use_iterative)
    if error:
        return error

    max_features_limit = app.settings.iterative_max_calls
    truncated = False
    features_returned = 0

    try:
        if use_iterative:
            features, features_returned, truncated = await _run_iterative_search(
                app,
                geom,
                layer_names,
                limit,
            )
        else:
            features, truncated = await search_across_layers(
                app,
                layer_names,
                POLYGON_PREFERRED_LAYERS,
                search_fn=lambda cls: app.client.search_in_contour(geom, cls),
                limit=limit,
            )
            features_returned = len(features)
    except Exception as exc:
        return fail(
            exc,
            not_found_payload={
                "query": {"area_km2_approx": area_km2},
                "items": [],
                "total_found": 0,
                "layer_counts": {},
                "iterative": use_iterative,
            },
        )

    iterative_limits = None
    if use_iterative:
        iterative_limits = IterativeLimits(
            max_features=max_features_limit,
            max_levels=app.settings.iterative_max_levels,
            features_returned=features_returned,
            truncated=truncated,
        ).model_dump()

    if not features:
        return ok(
            {
                "items": [],
                "total_found": 0,
                "layer_counts": {},
                "query": {"area_km2_approx": area_km2},
                "partial": False,
                "iterative": use_iterative,
                "iterative_limits": iterative_limits,
            }
        )

    items = []
    layer_counts: dict[str, int] = defaultdict(int)
    for feat in features:
        item = extract_feature(feat, human_readable=human_readable, include_coordinates=True)
        items.append(item)
        layer_counts[item["layer_name"]] += 1

    return ok(
        {
            "items": items,
            "total_found": len(features),
            "layer_counts": dict(layer_counts),
            "query": {"area_km2_approx": area_km2},
            "partial": truncated,
            "iterative": use_iterative,
            "iterative_limits": iterative_limits,
        }
    )


def register(server: FastMCP) -> None:
    """Register search_in_polygon tool with the server."""
    server.tool(
        name="search_in_polygon",
        description=(
            "Search for real estate objects within a geographic polygon area. "
            "Accepts GeoJSON Polygon or MultiPolygon. Uses auto-splitting iterative search "
            "by default (handles any size up to 50 iterations / 3 levels)."
            "\n\n"
            "WHEN TO USE:"
            "\n- You have a GeoJSON polygon defining a search area"
            "\n- You need all features within a region (e.g., a construction site, neighborhood)"
            "\n\n"
            "PARAMETERS:"
            "\n- geojson_polygon: GeoJSON dict with Polygon or MultiPolygon coordinates (EPSG:4326)"
            "\n- layer_names: Optional list of layer names to narrow the search"
            "\n- use_iterative (default=True): Auto-splits large areas into sub-queries."
            "\n  Set to False for small areas (<~2 km²) to use direct single-query search."
            "\n\n"
            "RETURNS: JSON with items[], total_found, layer_counts, iterative_limits."
            "\nEmpty items = nothing found in this area."
            "\niterative_limits shows sub-iteration usage and truncation status."
        ),
    )(search_in_polygon_impl)
