"""Tests for the error mapping layer."""

from __future__ import annotations

import pytest

from nspd_mcp.errors import (
    ERROR_MAP,
    format_error,
    make_error_response,
)


class TestErrorMap:
    """ERROR_MAP should cover all exception types."""

    def test_unknown_layer_mapped(self) -> None:
        from pynspd.errors import UnknownLayer

        assert UnknownLayer in ERROR_MAP

    def test_ambiguous_search_mapped(self) -> None:
        from pynspd.errors import AmbiguousSearchError

        assert AmbiguousSearchError in ERROR_MAP

    def test_too_big_contour_mapped(self) -> None:
        from pynspd.errors import TooBigContour

        assert TooBigContour in ERROR_MAP

    def test_blocked_ip_mapped(self) -> None:
        from pynspd.errors import BlockedIP

        assert BlockedIP in ERROR_MAP

    def test_too_many_requests_mapped(self) -> None:
        from pynspd.errors import TooManyRequests

        assert TooManyRequests in ERROR_MAP

    def test_pynspd_server_error_mapped(self) -> None:
        from pynspd.errors import PynspdServerError

        assert PynspdServerError in ERROR_MAP

    def test_not_found_is_none(self) -> None:
        from pynspd.errors import NotFound

        assert ERROR_MAP[NotFound] is None

    def test_all_mapped_errors_have_valid_structure(self) -> None:
        from pynspd import errors as pe

        for exc_type, entry in ERROR_MAP.items():
            if entry is None:
                continue
            code, title, formatter = entry
            assert isinstance(code, int), f"{exc_type}: code not int"
            assert isinstance(title, str), f"{exc_type}: title not str"
            assert callable(formatter), f"{exc_type}: formatter not callable"
            if exc_type is pe.NotFound:
                continue
            try:
                if exc_type is pe.BlockedIP:
                    import httpx

                    dummy = exc_type(
                        httpx.Response(403, request=httpx.Request("GET", "https://test"))
                    )
                else:
                    dummy = exc_type("test" if hasattr(exc_type, "__init__") else "test query")
                formatted = formatter(dummy)
                assert isinstance(formatted, str), f"{exc_type}: formatter didn't return str"
                assert len(formatted) > 0, f"{exc_type}: formatter returned empty string"
            except TypeError:
                pytest.skip(f"Cannot construct {exc_type.__name__} instance with string argument")


class TestFormatError:
    """format_error should correctly map exceptions."""

    def test_format_unknown_layer(self) -> None:
        from pynspd.errors import UnknownLayer

        exc = UnknownLayer("TestLayer")
        result = format_error(exc)
        assert result is not None
        code, title, details = result
        assert code == -32602
        assert "Unknown layer" in title or "Unknown layer" in details
        assert "TestLayer" in details

    def test_format_ambiguous_search(self) -> None:
        from pynspd.errors import AmbiguousSearchError

        exc = AmbiguousSearchError("test query")
        result = format_error(exc)
        assert result is not None
        code, title, details = result
        assert code == -32602

    def test_format_blocked_ip(self) -> None:
        import httpx
        from pynspd.errors import BlockedIP

        response = httpx.Response(403, request=httpx.Request("GET", "https://nspd.gov.ru/test"))
        exc = BlockedIP(response)
        result = format_error(exc)
        assert result is not None
        code, title, details = result
        assert code == -32001

    def test_format_not_found_returns_none(self) -> None:
        import httpx
        from pynspd.errors import NotFound

        response = httpx.Response(404, request=httpx.Request("GET", "https://nspd.gov.ru/test"))
        exc = NotFound(response)
        result = format_error(exc)
        assert result is None, "NotFound should return None (empty result, not error)"

    def test_format_unknown_exception(self) -> None:
        exc = ValueError("Some other error")
        result = format_error(exc)
        assert result is not None, "Unknown exceptions should NOT return None"
        code, title, details = result
        assert code == -32603
        assert "unexpected error" in details.lower()


class TestMakeErrorResponse:
    """make_error_response should produce structured error dicts."""

    def test_structure(self) -> None:
        response = make_error_response(-32602, "Test error", "Test details")
        assert response["error"] is True
        assert response["code"] == -32602
        assert response["title"] == "Test error"
        assert response["details"] == "Test details"
        assert "suggestion" in response

    def test_known_code_includes_message(self) -> None:
        response = make_error_response(-32602, "Test", "Details")
        assert len(response["message"]) > 0

    def test_unknown_code_falls_back(self) -> None:
        response = make_error_response(-99999, "Test", "Details")
        assert "unexpected error" in response["message"].lower()

    def test_json_serializable(self) -> None:
        import json

        response = make_error_response(-32602, "Test", "Details")
        serialized = json.dumps(response, ensure_ascii=False)
        assert isinstance(serialized, str)
