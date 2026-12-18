"""Streamlit web interface for the local LibreTranslate Language Translation Tool."""

from __future__ import annotations

import json

import streamlit as st

from src.client import (
    LanguageOption,
    LibreTranslateClient,
    ServerUnavailableError,
    TranslationAPIError,
)
from src.config import load_config
from src.state import (
    AUTO_DETECT_CODE,
    build_language_name_map,
    choose_default_pair,
    format_language_label,
    get_source_options,
    get_valid_target_codes,
    swap_language_pair,
)


def render_copy_button(text_to_copy: str) -> None:
    """Render a one-click Copy to Clipboard button for translated output."""
    escaped_text = json.dumps(text_to_copy).replace("<", "\\u003c")
    st.iframe(
        f"""
        <div style="display:flex;align-items:center;gap:10px;font-family:sans-serif;">
          <button id="copy-btn" type="button" style="
            background-color:#0e7490;
            color:#ffffff;
            border:none;
            border-radius:6px;
            padding:8px 16px;
            font-size:14px;
            font-weight:600;
            cursor:pointer;
          ">Copy Translated Text</button>
          <span id="copy-status" style="font-size:13px;color:#15803d;font-weight:500;"></span>
        </div>
        <script>
          const text = {escaped_text};
          const btn = document.getElementById("copy-btn");
          const status = document.getElementById("copy-status");
          btn.addEventListener("click", async () => {{
            try {{
              if (navigator.clipboard && window.isSecureContext) {{
                await navigator.clipboard.writeText(text);
              }} else {{
                const ta = document.createElement("textarea");
                ta.value = text;
                ta.style.position = "fixed";
                ta.style.left = "-9999px";
                document.body.appendChild(ta);
                ta.focus();
                ta.select();
                document.execCommand("copy");
                document.body.removeChild(ta);
              }}
              status.textContent = "Copied to clipboard!";
              setTimeout(() => {{ status.textContent = ""; }}, 2500);
            }} catch (err) {{
              status.style.color = "#b91c1c";
              status.textContent = "Copy failed. Please copy manually from the box above.";
            }}
          }});
        </script>
        """,
        height=46,
    )


def init_session_state(default_url: str, default_api_key: str) -> None:
    """Initialize required Streamlit session state keys."""
    defaults = {
        "api_url": default_url,
        "api_key": default_api_key,
        "source_text": "",
        "translated_text": "",
        "translated_output_display": "",
        "source_lang": None,
        "target_lang": None,
        "detected_lang": None,
        "detected_confidence": None,
        "swap_notice": None,
        "error_message": None,
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def render_server_offline_banner(api_url: str, error_detail: str) -> None:
    """Display clear instructions when the LibreTranslate server is unreachable."""
    st.error(
        f"**Translation server is not running or unreachable at `{api_url}`.**\n\n"
        f"Details: {error_detail}\n\n"
        "Start the local LibreTranslate server in a separate terminal before translating:\n"
        "```powershell\n"
        ".\\scripts\\start_server.ps1\n"
        "```\n"
        "Or directly with the project virtual environment:\n"
        "```powershell\n"
        ".\\.venv\\Scripts\\python.exe run_translation_server.py\n"
        "```"
    )
    if st.button("Retry Connection", type="primary"):
        st.rerun()


def ensure_valid_selected_languages(
    languages: list[LanguageOption], auto_detect_supported: bool
) -> None:
    """Ensure session_state source_lang and target_lang match available server models."""
    source_options = get_source_options(languages, auto_detect_supported)
    default_source, default_target = choose_default_pair(languages)

    if st.session_state.source_lang not in source_options:
        st.session_state.source_lang = default_source

    valid_targets = get_valid_target_codes(st.session_state.source_lang, languages)
    if st.session_state.target_lang not in valid_targets:
        st.session_state.target_lang = (
            default_target if default_target in valid_targets else valid_targets[0]
        )


def handle_swap(languages: list[LanguageOption]) -> None:
    """Swap source/target languages and move translated output into source input."""
    new_source, new_target, notice = swap_language_pair(
        source_code=st.session_state.source_lang,
        target_code=st.session_state.target_lang,
        languages=languages,
        detected_source_code=st.session_state.detected_lang,
    )
    st.session_state.swap_notice = notice
    if (new_source, new_target) != (
        st.session_state.source_lang,
        st.session_state.target_lang,
    ):
        st.session_state.source_lang = new_source
        st.session_state.target_lang = new_target
        if st.session_state.translated_text:
            st.session_state.source_text = st.session_state.translated_text
            st.session_state.translated_text = ""
        st.session_state.detected_lang = None
        st.session_state.detected_confidence = None


def handle_clear() -> None:
    """Clear source input, translation output, and status notices."""
    st.session_state.source_text = ""
    st.session_state.translated_text = ""
    st.session_state.detected_lang = None
    st.session_state.detected_confidence = None
    st.session_state.swap_notice = None
    st.session_state.error_message = None


def main() -> None:
    config = load_config()
    st.set_page_config(
        page_title="Language Translation Tool",
        page_icon="🌐",
        layout="wide",
    )
    init_session_state(
        default_url=config.libretranslate_url,
        default_api_key=config.libretranslate_api_key,
    )

    st.title("Language Translation Tool")
    st.caption("Powered by a local self-hosted LibreTranslate server")

    with st.sidebar:
        st.header("Server Settings")
        st.text_input(
            "LibreTranslate URL",
            key="api_url",
            help="Default local endpoint: http://localhost:5000",
        )
        st.text_input(
            "API Key (optional)",
            key="api_key",
            type="password",
            help="Not required for the local LibreTranslate server.",
        )

    api_url = st.session_state.api_url.strip() or config.libretranslate_url
    client = LibreTranslateClient(
        base_url=api_url,
        api_key=st.session_state.api_key,
        timeout=config.request_timeout_seconds,
    )

    languages: list[LanguageOption] = []
    settings: dict = {}
    server_error: str | None = None

    try:
        client.check_health()
        languages = client.get_languages()
        try:
            settings = client.get_frontend_settings()
        except TranslationAPIError:
            settings = {}
    except ServerUnavailableError as exc:
        server_error = str(exc)
    except TranslationAPIError as exc:
        server_error = str(exc)

    with st.sidebar:
        if server_error:
            st.error("Server status: Offline")
        else:
            st.success("Server status: Connected")
            if languages:
                st.markdown("**Loaded Languages:**")
                for lang in languages:
                    st.write(f"- {lang.name} (`{lang.code}`)")
            char_limit = settings.get("charLimit", -1)
            if isinstance(char_limit, int) and char_limit > 0:
                st.caption(f"Server character limit: {char_limit}")

    if server_error:
        render_server_offline_banner(api_url, server_error)
        return

    if not languages:
        st.warning(
            "The translation server is running, but no language models are loaded. "
            "Run `.\\.venv\\Scripts\\python.exe run_translation_server.py --install-only` "
            "and restart the server."
        )
        return

    auto_detect_supported = True
    if isinstance(settings.get("language"), dict):
        auto_detect_supported = bool(settings["language"].get("source"))

    ensure_valid_selected_languages(languages, auto_detect_supported)
    name_map = build_language_name_map(languages)
    source_options = get_source_options(languages, auto_detect_supported)

    col_src, col_swap, col_tgt = st.columns([5, 1, 5])
    with col_src:
        st.selectbox(
            "Source Language",
            options=source_options,
            key="source_lang",
            format_func=lambda code: format_language_label(code, name_map),
        )

    valid_targets = get_valid_target_codes(st.session_state.source_lang, languages)
    if st.session_state.target_lang not in valid_targets:
        st.session_state.target_lang = valid_targets[0]

    with col_swap:
        st.markdown("<div style='height: 28px;'></div>", unsafe_allow_html=True)
        st.button(
            "⇄ Swap",
            use_container_width=True,
            on_click=handle_swap,
            args=(languages,),
            help="Swap source and target languages",
        )

    with col_tgt:
        st.selectbox(
            "Target Language",
            options=valid_targets,
            key="target_lang",
            format_func=lambda code: format_language_label(code, name_map),
        )

    if st.session_state.swap_notice:
        st.info(st.session_state.swap_notice)
        st.session_state.swap_notice = None

    left_col, right_col = st.columns(2)

    with left_col:
        st.text_area(
            "Text to Translate",
            key="source_text",
            height=220,
            placeholder="Enter text to translate...",
        )
        char_count = len(st.session_state.source_text)
        st.caption(f"Characters: {char_count}")

        btn_translate, btn_detect, btn_clear = st.columns([2, 2, 1])
        translate_clicked = btn_translate.button(
            "Translate", type="primary", use_container_width=True
        )
        detect_clicked = btn_detect.button(
            "Detect Language", use_container_width=True
        )
        btn_clear.button("Clear", use_container_width=True, on_click=handle_clear)

    if detect_clicked:
        st.session_state.error_message = None
        if not st.session_state.source_text.strip():
            st.session_state.error_message = "Please enter text before detecting its language."
        else:
            try:
                detections = client.detect_language(st.session_state.source_text)
                if detections:
                    top = detections[0]
                    st.session_state.detected_lang = top.language
                    st.session_state.detected_confidence = top.confidence
                else:
                    st.session_state.error_message = "Could not detect the source language."
            except (ServerUnavailableError, TranslationAPIError) as exc:
                st.session_state.error_message = str(exc)

    if translate_clicked:
        st.session_state.error_message = None
        if not st.session_state.source_text.strip():
            st.session_state.error_message = "Please enter text to translate."
        else:
            try:
                result = client.translate_text(
                    text=st.session_state.source_text,
                    source=st.session_state.source_lang,
                    target=st.session_state.target_lang,
                )
                st.session_state.translated_text = result.translated_text
                if result.detected_language:
                    st.session_state.detected_lang = result.detected_language
                    st.session_state.detected_confidence = result.detected_confidence
                elif st.session_state.source_lang != AUTO_DETECT_CODE:
                    st.session_state.detected_lang = None
                    st.session_state.detected_confidence = None
            except (ServerUnavailableError, TranslationAPIError) as exc:
                st.session_state.error_message = str(exc)

    with right_col:
        st.session_state.translated_output_display = st.session_state.translated_text
        st.text_area(
            "Translated Result",
            height=220,
            key="translated_output_display",
            placeholder="Translation will appear here...",
        )

        if st.session_state.detected_lang:
            detected_label = format_language_label(
                st.session_state.detected_lang, name_map
            )
            conf = st.session_state.detected_confidence
            conf_text = f" ({conf:.0f}% confidence)" if conf is not None else ""
            st.caption(f"Detected language: **{detected_label}**{conf_text}")

        if st.session_state.translated_text:
            render_copy_button(st.session_state.translated_text)

    if st.session_state.error_message:
        st.error(st.session_state.error_message)


if __name__ == "__main__":
    main()
