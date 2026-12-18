"""Pure state and language-selection helpers for the translation UI."""

from __future__ import annotations

from src.client import LanguageOption

AUTO_DETECT_CODE = "auto"
AUTO_DETECT_LABEL = "Auto Detect"


def build_language_name_map(languages: list[LanguageOption]) -> dict[str, str]:
    """Return mapping of language code -> display name."""
    return {lang.code: lang.name for lang in languages}


def format_language_label(code: str, name_map: dict[str, str]) -> str:
    """Format a language code into a user-friendly label."""
    if code == AUTO_DETECT_CODE:
        return AUTO_DETECT_LABEL
    name = name_map.get(code)
    return f"{name} ({code})" if name else code


def get_source_options(
    languages: list[LanguageOption], auto_detect_supported: bool = True
) -> list[str]:
    """Return ordered list of selectable source language codes."""
    codes = [lang.code for lang in languages]
    if auto_detect_supported:
        return [AUTO_DETECT_CODE, *codes]
    return codes


def get_valid_target_codes(
    source_code: str, languages: list[LanguageOption]
) -> list[str]:
    """Return valid target language codes for the selected source language."""
    if not languages:
        return []

    all_codes = [lang.code for lang in languages]
    if source_code == AUTO_DETECT_CODE:
        seen: set[str] = set()
        targets: list[str] = []
        for lang in languages:
            candidate_pool = lang.targets if lang.targets else tuple(all_codes)
            for target in candidate_pool:
                if target not in seen:
                    seen.add(target)
                    targets.append(target)
        return targets

    selected = next((lang for lang in languages if lang.code == source_code), None)
    if selected is None:
        return all_codes

    pool = list(selected.targets) if selected.targets else list(all_codes)
    filtered = [code for code in pool if code != source_code]
    return filtered if filtered else pool


def choose_default_pair(languages: list[LanguageOption]) -> tuple[str, str]:
    """Choose sensible default source and target language codes."""
    codes = [lang.code for lang in languages]
    if not codes:
        return AUTO_DETECT_CODE, ""
    default_source = "en" if "en" in codes else codes[0]
    valid_targets = get_valid_target_codes(default_source, languages)
    if "hi" in valid_targets:
        default_target = "hi"
    elif valid_targets:
        default_target = valid_targets[0]
    else:
        default_target = codes[0]
    return default_source, default_target


def swap_language_pair(
    source_code: str,
    target_code: str,
    languages: list[LanguageOption],
    detected_source_code: str | None = None,
) -> tuple[str, str, str | None]:
    """Swap source and target language codes safely.

    Returns:
        (new_source_code, new_target_code, warning_message_or_none)
    """
    available_codes = {lang.code for lang in languages}
    if not available_codes:
        return source_code, target_code, "No languages are loaded from the server."

    if source_code == AUTO_DETECT_CODE:
        if not detected_source_code or detected_source_code not in available_codes:
            return (
                source_code,
                target_code,
                "Cannot swap while 'Auto Detect' is selected without a detected language. "
                "Translate or detect the text first, or choose a specific source language.",
            )
        resolved_source = detected_source_code
    else:
        resolved_source = source_code

    if target_code not in available_codes:
        return (
            source_code,
            target_code,
            f"Target language '{target_code}' cannot be used as a source language.",
        )

    new_source = target_code
    valid_targets_for_new_source = get_valid_target_codes(new_source, languages)
    if resolved_source in valid_targets_for_new_source:
        new_target = resolved_source
        return new_source, new_target, None

    if valid_targets_for_new_source:
        fallback = valid_targets_for_new_source[0]
        return (
            new_source,
            fallback,
            f"Swapped source to '{new_source}', but '{resolved_source}' is not a supported "
            f"target for '{new_source}'. Selected '{fallback}' instead.",
        )

    return (
        source_code,
        target_code,
        f"No valid target languages found for '{new_source}'.",
    )
