"""Live integration tests against the local LibreTranslate server at http://localhost:5000.

Run with:
    $env:RUN_LIVE_TESTS = "1"; .\\.venv\\Scripts\\python.exe -m pytest tests/test_integration.py -v
"""

from __future__ import annotations

import os

import pytest

from src.client import LibreTranslateClient
from src.config import load_config

pytestmark = pytest.mark.skipif(
    os.getenv("RUN_LIVE_TESTS") != "1",
    reason="Set RUN_LIVE_TESTS=1 with the local LibreTranslate server running on http://localhost:5000.",
)


def _live_client() -> LibreTranslateClient:
    config = load_config()
    return LibreTranslateClient(
        base_url=config.libretranslate_url,
        api_key=config.libretranslate_api_key,
        timeout=30.0,
    )


def test_live_server_health_and_languages() -> None:
    client = _live_client()
    health = client.check_health()
    assert isinstance(health, dict)

    languages = client.get_languages()
    codes = {lang.code for lang in languages}
    assert {"en", "hi"}.issubset(codes)


def test_live_english_to_hindi_translation() -> None:
    client = _live_client()
    result = client.translate_text(
        text="Good morning, how are you?",
        source="en",
        target="hi",
    )
    assert result.translated_text.strip() != ""
    assert result.translated_text != "Good morning, how are you?"
    # Verify Devanagari script characters appear in Hindi output
    assert any("\u0900" <= ch <= "\u097f" for ch in result.translated_text)


def test_live_hindi_to_english_translation() -> None:
    client = _live_client()
    result = client.translate_text(
        text="सुप्रभात, आप कैसे हैं?",
        source="hi",
        target="en",
    )
    assert result.translated_text.strip() != ""
    assert any("a" <= ch.lower() <= "z" for ch in result.translated_text)


def test_live_auto_detect_and_detect_endpoint() -> None:
    client = _live_client()
    detections = client.detect_language("This is a test sentence in English.")
    assert detections
    assert detections[0].language == "en"

    auto_result = client.translate_text(
        text="Welcome to the translation tool.",
        source="auto",
        target="hi",
    )
    assert auto_result.translated_text.strip() != ""
    assert auto_result.detected_language == "en"
    assert any("\u0900" <= ch <= "\u097f" for ch in auto_result.translated_text)
