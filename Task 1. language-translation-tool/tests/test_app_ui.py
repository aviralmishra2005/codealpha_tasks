"""UI behavior tests using Streamlit's AppTest harness."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

from src.client import (
    DetectionResult,
    LanguageOption,
    ServerUnavailableError,
    TranslationResult,
)

APP_PATH = Path(__file__).resolve().parent.parent / "app.py"


def test_app_reports_when_translation_server_is_offline() -> None:
    with patch(
        "src.client.LibreTranslateClient.check_health",
        side_effect=ServerUnavailableError("Cannot connect to http://localhost:5000"),
    ):
        at = AppTest.from_file(APP_PATH, default_timeout=15)
        at.run()

        assert not at.exception
        error_texts = [el.value for el in at.error]
        assert any("Translation server is not running" in msg for msg in error_texts)
        assert any(btn.label == "Retry Connection" for btn in at.button)


def test_app_translate_detect_and_swap_flow() -> None:
    sample_langs = [
        LanguageOption(code="en", name="English", targets=("hi",)),
        LanguageOption(code="hi", name="Hindi", targets=("en",)),
    ]

    with (
        patch("src.client.LibreTranslateClient.check_health", return_value={"status": "ok"}),
        patch("src.client.LibreTranslateClient.get_languages", return_value=sample_langs),
        patch(
            "src.client.LibreTranslateClient.get_frontend_settings",
            return_value={"charLimit": -1, "language": {"source": {"code": "auto"}}},
        ),
        patch(
            "src.client.LibreTranslateClient.translate_text",
            return_value=TranslationResult(
                translated_text="नमस्ते",
                detected_language="en",
                detected_confidence=99.0,
            ),
        ),
        patch(
            "src.client.LibreTranslateClient.detect_language",
            return_value=[DetectionResult(language="en", confidence=98.0)],
        ),
    ):
        at = AppTest.from_file(APP_PATH, default_timeout=15)
        at.run()
        assert not at.exception

        # Enter text and translate
        at.text_area(key="source_text").input("Hello").run()
        translate_btn = next(b for b in at.button if b.label == "Translate")
        translate_btn.click().run()

        assert at.session_state["translated_text"] == "नमस्ते"
        assert at.session_state["translated_output_display"] == "नमस्ते"

        # Swap languages and verify text and language codes swapped
        swap_btn = next(b for b in at.button if "Swap" in b.label)
        swap_btn.click().run()

        assert at.session_state["source_lang"] == "hi"
        assert at.session_state["target_lang"] == "en"
        assert at.session_state["source_text"] == "नमस्ते"
        assert at.session_state["translated_text"] == ""
