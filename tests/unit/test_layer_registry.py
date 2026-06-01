"""Tests for the layer registry module."""

from __future__ import annotations

import pytest

from nspd_mcp import layer_registry
from nspd_mcp.layer_registry import (
    COORDS_PREFERRED_LAYERS,
    DEFAULT_LAYER_TITLES,
    POLYGON_PREFERRED_LAYERS,
    build_layer_registry,
    resolve_layers,
)


class TestBuildLayerRegistry:
    """build_layer_registry should introspect pynspd's layer definitions."""

    def test_returns_dict(self) -> None:
        registry = build_layer_registry()
        assert isinstance(registry, dict)

    def test_has_default_layers(self) -> None:
        registry = build_layer_registry()
        for title in DEFAULT_LAYER_TITLES:
            assert title in registry, f"Missing default layer: {title}"

    def test_all_entries_have_layer_meta(self) -> None:
        registry = build_layer_registry()
        for title, cls in registry.items():
            assert hasattr(cls, "layer_meta"), f"{title}: missing layer_meta"
            meta = cls.layer_meta
            assert meta.title == title, f"{title}: meta.title mismatch"

    def test_reasonable_number_of_layers(self) -> None:
        registry = build_layer_registry()
        # NSPD typically has 50-70 layers
        assert len(registry) >= 40, f"Expected at least 40 layers, got {len(registry)}"
        assert len(registry) <= 100, f"Expected at most 100 layers, got {len(registry)}"


class TestResolveLayers:
    """resolve_layers should convert layer names to classes."""

    def test_none_returns_none(self) -> None:
        registry = build_layer_registry()
        result = resolve_layers(registry, None)
        assert result is None

    def test_known_layer(self) -> None:
        registry = build_layer_registry()
        result = resolve_layers(registry, ["Земельные участки из ЕГРН"])
        assert result is not None
        assert len(result) == 1

    def test_unknown_layer_raises_error(self) -> None:
        registry = build_layer_registry()
        from pynspd.errors import UnknownLayer

        with pytest.raises(UnknownLayer):
            resolve_layers(registry, ["NonExistentLayer"])

    def test_mixed_known_and_unknown(self) -> None:
        registry = build_layer_registry()
        result = resolve_layers(
            registry,
            [
                "Земельные участки из ЕГРН",
                "NonExistentLayer",
                "Здания",
            ],
        )
        assert result is not None
        assert len(result) == 2  # Only 2 valid layers

    def test_default_layer_titles_are_valid(self) -> None:
        registry = build_layer_registry()
        for title in DEFAULT_LAYER_TITLES:
            assert title in registry, f"Default layer '{title}' not found in registry"


class TestPreferredLayerLists:
    """POLYGON_PREFERRED_LAYERS and COORDS_PREFERRED_LAYERS integrity."""

    def test_polygon_preferred_not_empty(self) -> None:
        assert len(POLYGON_PREFERRED_LAYERS) > 0

    def test_coords_preferred_not_empty(self) -> None:
        assert len(COORDS_PREFERRED_LAYERS) > 0

    def test_coords_has_more_than_polygon(self) -> None:
        """Coordinate search extends polygon defaults with extra layers."""
        assert len(COORDS_PREFERRED_LAYERS) > len(POLYGON_PREFERRED_LAYERS)

    def test_polygon_preferred_equals_base(self) -> None:
        """Polygon layer list should be identical to ``list(_BASE_LAYERS)``."""
        assert POLYGON_PREFERRED_LAYERS == list(layer_registry._BASE_LAYERS)

    def test_all_layer_names_are_strings(self) -> None:
        for name in POLYGON_PREFERRED_LAYERS + COORDS_PREFERRED_LAYERS:
            assert isinstance(name, str), f"Expected str, got {type(name)}: {name!r}"

    def test_all_preferred_layers_exist_in_registry(self) -> None:
        registry = build_layer_registry()
        for name in POLYGON_PREFERRED_LAYERS + COORDS_PREFERRED_LAYERS:
            assert name in registry, f"Layer '{name}' not found in registry"

    def test_preferred_lists_are_independent_copies(self) -> None:
        """``list(_BASE_LAYERS)`` creates independent copies — mutating one
        must never affect the others (no aliasing)."""
        base = layer_registry._BASE_LAYERS
        copy1 = list(base)
        copy2 = list(base)
        assert copy1 is not copy2, "list() should create distinct objects"
        copy1.append("__test__")
        assert "__test__" not in copy2, "copy2 should be unaffected by copy1 mutation"
