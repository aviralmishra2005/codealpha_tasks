"""Unit tests for UI language-state helpers."""

from __future__ import annotations

from src.client import LanguageOption
from src.state import (
    AUTO_DETECT_CODE,
    build_language_name_map,
    choose_default_pair,
    format_language_label,
    get_source_options,
    get_valid_target_codes,
    swap_language_pair,
)


def _sample_languages() -> list[LanguageOption]:
    return [
        LanguageOption(code="en", name="English", targets=("hi",)),
        LanguageOption(code="hi", name="Hindi", targets=("en",)),
    ]


def test_get_source_options_with_and_without_auto_detect() -> None:
    langs = _sample_languages()
    assert get_source_options(langs, auto_detect_supported=True) == ["auto", "en", "hi"]
    assert get_source_options(langs, auto_detect_supported=False) == ["en", "hi"]


def test_get_valid_target_codes_filters_source() -> None:
    langs = _sample_languages()
    assert get_valid_target_codes("en", langs) == ["hi"]
    assert get_valid_target_codes("hi", langs) == ["en"]
    assert get_valid_target_codes(AUTO_DETECT_CODE, langs) == ["hi", "en"]


def test_choose_default_pair_prefers_en_to_hi() -> None:
    langs = _sample_languages()
    assert choose_default_pair(langs) == ("en", "hi")


def test_swap_explicit_languages() -> None:
    langs = _sample_languages()
    new_src, new_tgt, notice = swap_language_pair("en", "hi", langs)
    assert (new_src, new_tgt, notice) == ("hi", "en", None)


def test_swap_auto_detect_uses_detected_language() -> None:
    langs = _sample_languages()
    new_src, new_tgt, notice = swap_language_pair(
        AUTO_DETECT_CODE, "hi", langs, detected_source_code="en"
    )
    assert (new_src, new_tgt, notice) == ("hi", "en", None)


def test_swap_auto_detect_without_detected_language_warns() -> None:
    langs = _sample_languages()
    new_src, new_tgt, notice = swap_language_pair(
        AUTO_DETECT_CODE, "hi", langs, detected_source_code=None
    )
    assert new_src == AUTO_DETECT_CODE
    assert new_tgt == "hi"
    assert notice is not None
    assert "Cannot swap" in notice


def test_swap_falls_back_when_reverse_pair_unsupported() -> None:
    langs = [
        LanguageOption(code="en", name="English", targets=("hi", "fr")),
        LanguageOption(code="hi", name="Hindi", targets=("en",)),
        LanguageOption(code="fr", name="French", targets=("en",)),
    ]
    new_src, new_tgt, notice = swap_language_pair("hi", "fr", langs)
    assert new_src == "fr"
    assert new_tgt == "en"
    assert notice is not None


def test_format_language_label() -> None:
    name_map = build_language_name_map(_sample_languages())
    assert format_language_label("auto", name_map) == "Auto Detect"
    assert format_language_label("hi", name_map) == "Hindi (hi)"
    assert format_language_label("xx", name_map) == "xx"
