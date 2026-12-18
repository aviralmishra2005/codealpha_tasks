"""Unit tests for LibreTranslateClient."""

from __future__ import annotations

from typing import Any
from unittest.mock import MagicMock

import pytest
import requests

from src.client import (
    DetectionResult,
    LanguageOption,
    LibreTranslateClient,
    ServerUnavailableError,
    TranslationAPIError,
)


def _mock_response(
    status_code: int = 200,
    json_data: Any = None,
    text: str = "",
) -> MagicMock:
    resp = MagicMock(spec=requests.Response)
    resp.status_code = status_code
    resp.text = text
    if json_data is None and text:
        resp.json.side_effect = ValueError("No JSON")
    else:
        resp.json.return_value = json_data
    return resp


def test_client_rejects_empty_url() -> None:
    with pytest.raises(ValueError):
        LibreTranslateClient(base_url="   ")


def test_check_health_success() -> None:
    session = MagicMock(spec=requests.Session)
    session.get.return_value = _mock_response(200, {"status": "ok"})

    client = LibreTranslateClient("http://localhost:5000/", session=session)
    assert client.check_health() == {"status": "ok"}
    session.get.assert_called_once_with("http://localhost:5000/health", timeout=30.0)


def test_check_health_falls_back_to_frontend_settings_on_404() -> None:
    session = MagicMock(spec=requests.Session)
    session.get.return_value = _mock_response(404, {"error": "Not found"})
    session.request.return_value = _mock_response(200, {"charLimit": -1})

    client = LibreTranslateClient("http://localhost:5000", session=session)
    assert client.check_health() == {"charLimit": -1}
    session.request.assert_called_once()


def test_check_health_raises_server_unavailable_on_connection_error() -> None:
    session = MagicMock(spec=requests.Session)
    session.get.side_effect = requests.ConnectionError("Connection refused")

    client = LibreTranslateClient("http://localhost:5000", session=session)
    with pytest.raises(ServerUnavailableError, match="Cannot connect"):
        client.check_health()


def test_get_languages_returns_sorted_options() -> None:
    session = MagicMock(spec=requests.Session)
    session.request.return_value = _mock_response(
        200,
        [
            {"code": "hi", "name": "Hindi", "targets": ["en"]},
            {"code": "en", "name": "English", "targets": ["hi"]},
        ],
    )

    client = LibreTranslateClient("http://localhost:5000", session=session)
    langs = client.get_languages()

    assert langs == [
        LanguageOption(code="en", name="English", targets=("hi",)),
        LanguageOption(code="hi", name="Hindi", targets=("en",)),
    ]


def test_detect_language_sorts_by_confidence_desc() -> None:
    session = MagicMock(spec=requests.Session)
    session.request.return_value = _mock_response(
        200,
        [
            {"language": "hi", "confidence": 12.0},
            {"language": "en", "confidence": 95.5},
        ],
    )

    client = LibreTranslateClient("http://localhost:5000", session=session)
    detections = client.detect_language("Hello world")

    assert detections == [
        DetectionResult(language="en", confidence=95.5),
        DetectionResult(language="hi", confidence=12.0),
    ]


def test_detect_language_rejects_blank_text() -> None:
    client = LibreTranslateClient("http://localhost:5000", session=MagicMock())
    with pytest.raises(ValueError):
        client.detect_language("   ")


def test_translate_text_parses_detected_language_and_api_key() -> None:
    session = MagicMock(spec=requests.Session)
    session.request.return_value = _mock_response(
        200,
        {
            "translatedText": "नमस्ते दुनिया",
            "detectedLanguage": {"language": "en", "confidence": 99.0},
        },
    )

    client = LibreTranslateClient(
        "http://localhost:5000", api_key="secret", session=session
    )
    result = client.translate_text("Hello world", source="auto", target="hi")

    assert result.translated_text == "नमस्ते दुनिया"
    assert result.detected_language == "en"
    assert result.detected_confidence == 99.0
    session.request.assert_called_once_with(
        method="POST",
        url="http://localhost:5000/translate",
        json={
            "q": "Hello world",
            "source": "auto",
            "target": "hi",
            "format": "text",
            "api_key": "secret",
        },
        timeout=30.0,
    )


def test_translate_text_raises_server_unavailable_on_timeout() -> None:
    session = MagicMock(spec=requests.Session)
    session.request.side_effect = requests.Timeout("timed out")

    client = LibreTranslateClient("http://localhost:5000", session=session)
    with pytest.raises(ServerUnavailableError, match="Timed out"):
        client.translate_text("Hello", source="en", target="hi")


def test_translate_text_raises_translation_api_error_with_json_detail() -> None:
    session = MagicMock(spec=requests.Session)
    session.request.return_value = _mock_response(
        400, {"error": "Invalid language code"}
    )

    client = LibreTranslateClient("http://localhost:5000", session=session)
    with pytest.raises(TranslationAPIError, match="HTTP 400: Invalid language code") as exc_info:
        client.translate_text("Hello", source="en", target="xx")
    assert exc_info.value.status_code == 400


def test_translate_text_raises_translation_api_error_on_invalid_json() -> None:
    session = MagicMock(spec=requests.Session)
    session.request.return_value = _mock_response(200, json_data=None, text="<html>oops</html>")

    client = LibreTranslateClient("http://localhost:5000", session=session)
    with pytest.raises(TranslationAPIError, match="invalid JSON"):
        client.translate_text("Hello", source="en", target="hi")
