"""Feature extraction helper — eliminates duplication across tool/resource modules.

Provides a single `extract_feature()` function that all tools use to convert
pynspd Feature objects into standardized FeatureResult dicts.
"""

from __future__ import annotations

import logging
from typing import Any

from nspd_mcp.infrastructure.helpers import cached_at
from nspd_mcp.types import FeatureResult

logger = logging.getLogger(__name__)


def extract_feature(
    feat: Any,
    human_readable: bool = True,
    include_coordinates: bool = False,
    cadastral_fallback: str = "",
) -> dict:
    """Extract a standard FeatureResult dict from a pynspd feature.

    Args:
        feat: A pynspd NspdFeature instance.
        human_readable: If True, use localized Russian property names.
        include_coordinates: If True, extract geometry coordinates.
        cadastral_fallback: Fallback cadastral number if not found in props.

    Returns:
        FeatureResult.model_dump() dict with standardized feature fields.
    """
    props = feat.properties
    opts = props.options

    if human_readable:
        try:
            raw_props = opts.model_dump_human_readable()
        except (AttributeError, TypeError, ValueError):
            raw_props = opts.model_dump()
    else:
        raw_props = opts.model_dump()

    cad_num = raw_props.get("cad_num")
    if not cad_num:
        cad_num = raw_props.get("cad_number", cadastral_fallback)
    address = raw_props.get("address")
    if address is None:
        address = raw_props.get("Адрес")
    area = raw_props.get("area")
    if area is None:
        area = raw_props.get("Площадь")
    if area is not None:
        try:
            area = float(area)
        except (ValueError, TypeError):
            logger.warning("Failed to parse area value: %r (cad_num=%s)", area, cad_num)
            area = None

    geom_type = feat.geometry.type if feat.geometry else None
    layer_name = props.category_name

    result = FeatureResult(
        cadastral_number=str(cad_num) if cad_num else "",
        address=str(address) if address else None,
        area=area,
        category=layer_name,
        layer_name=layer_name,
        geometry_type=geom_type,
        additional_props=raw_props,
        cached_at=cached_at(),
    )

    if include_coordinates:
        coordinates = None
        if feat.geometry:
            try:
                coords = feat.geometry.model_dump()
                coordinates = coords.get("coordinates")
            except (AttributeError, TypeError, ValueError) as exc:
                logger.warning("Failed to extract coordinates: %s", exc)
        result.coordinates = coordinates

    return result.model_dump()
