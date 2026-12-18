"""HTTP client for interacting with a LibreTranslate API server."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import requests


class LibreTranslateError(Exception):
    """Base exception for LibreTranslate client errors."""


class ServerUnavailableError(LibreTranslateError):
    """Raised when the LibreTranslate server cannot be reached or times out."""


class TranslationAPIError(LibreTranslateError):
    """Raised when the LibreTranslate server returns an error response."""

    def __init__(self, message: str, status_code: int | None = None) -> None:
        super().__init__(message)
        self.status_code = status_code


@dataclass(frozen=True)
class LanguageOption:
    """Represents a supported language and its valid target language codes."""

    code: str
    name: str
    targets: tuple[str, ...]


@dataclass(frozen=True)
class DetectionResult:
    """Represents a language detection candidate returned by /detect."""

    language: str
    confidence: float


@dataclass(frozen=True)
class TranslationResult:
    """Represents the translation response returned by /translate."""

    translated_text: str
    detected_language: str | None = None
    detected_confidence: float | None = None


class LibreTranslateClient:
    """Synchronous HTTP client for LibreTranslate endpoints."""

    def __init__(
        self,
        base_url: str = "http://localhost:5000",
        api_key: str = "",
        timeout: float = 30.0,
        session: requests.Session | None = None,
    ) -> None:
        self.base_url = base_url.strip().rstrip("/")
        if not self.base_url:
            raise ValueError("base_url must not be empty.")
        self.api_key = api_key.strip()
        self.timeout = timeout
        self._session = session or requests.Session()

    def check_health(self) -> dict[str, Any]:
        """Verify that the LibreTranslate server is running and responsive."""
        try:
            response = self._session.get(
                f"{self.base_url}/health", timeout=self.timeout
            )
            if response.status_code == 404:
                return self.get_frontend_settings()
            self._raise_for_status(response)
            data = self._parse_json(response)
            return data if isinstance(data, dict) else {"status": "ok"}
        except ServerUnavailableError:
            raise
        except TranslationAPIError:
            raise
        except requests.RequestException as exc:
            raise ServerUnavailableError(
                f"Cannot connect to LibreTranslate server at {self.base_url}: {exc}"
            ) from exc

    def get_frontend_settings(self) -> dict[str, Any]:
        """Fetch server configuration details from /frontend/settings."""
        data = self._request_json("GET", "/frontend/settings")
        if not isinstance(data, dict):
            raise TranslationAPIError("Unexpected response from /frontend/settings.")
        return data

    def get_languages(self) -> list[LanguageOption]:
        """Fetch supported languages and their valid target codes from /languages."""
        data = self._request_json("GET", "/languages")
        if not isinstance(data, list):
            raise TranslationAPIError("Unexpected response format from /languages.")

        languages: list[LanguageOption] = []
        for item in data:
            if not isinstance(item, dict):
                continue
            code = str(item.get("code", "")).strip()
            name = str(item.get("name", code)).strip()
            raw_targets = item.get("targets") or []
            targets = tuple(str(t).strip() for t in raw_targets if str(t).strip())
            if code:
                languages.append(LanguageOption(code=code, name=name, targets=targets))

        languages.sort(key=lambda lang: lang.name.lower())
        return languages

    def detect_language(self, text: str) -> list[DetectionResult]:
        """Detect the probable language(s) of the input text via POST /detect."""
        cleaned = text.strip()
        if not cleaned:
            raise ValueError("Input text must not be empty for language detection.")

        payload: dict[str, Any] = {"q": cleaned}
        if self.api_key:
            payload["api_key"] = self.api_key

        data = self._request_json("POST", "/detect", json_body=payload)
        if not isinstance(data, list):
            raise TranslationAPIError("Unexpected response format from /detect.")

        results: list[DetectionResult] = []
        for item in data:
            if not isinstance(item, dict):
                continue
            lang = str(item.get("language", "")).strip()
            if not lang:
                continue
            try:
                confidence = float(item.get("confidence", 0.0))
            except (TypeError, ValueError):
                confidence = 0.0
            results.append(DetectionResult(language=lang, confidence=confidence))

        results.sort(key=lambda res: res.confidence, reverse=True)
        return results

    def translate_text(
        self, text: str, source: str, target: str
    ) -> TranslationResult:
        """Translate text from source language (or 'auto') to target language."""
        if not text.strip():
            raise ValueError("Text to translate must not be empty.")
        if not source.strip() or not target.strip():
            raise ValueError("Both source and target language codes are required.")

        payload: dict[str, Any] = {
            "q": text,
            "source": source.strip(),
            "target": target.strip(),
            "format": "text",
        }
        if self.api_key:
            payload["api_key"] = self.api_key

        data = self._request_json("POST", "/translate", json_body=payload)
        if not isinstance(data, dict) or "translatedText" not in data:
            raise TranslationAPIError("Missing 'translatedText' in /translate response.")

        translated = str(data["translatedText"])
        detected_lang: str | None = None
        detected_conf: float | None = None

        detected_info = data.get("detectedLanguage")
        if isinstance(detected_info, dict):
            raw_lang = detected_info.get("language")
            if raw_lang:
                detected_lang = str(raw_lang).strip()
            raw_conf = detected_info.get("confidence")
            if raw_conf is not None:
                try:
                    detected_conf = float(raw_conf)
                except (TypeError, ValueError):
                    detected_conf = None

        return TranslationResult(
            translated_text=translated,
            detected_language=detected_lang,
            detected_confidence=detected_conf,
        )

    def _request_json(
        self,
        method: str,
        endpoint: str,
        json_body: dict[str, Any] | None = None,
    ) -> Any:
        url = f"{self.base_url}{endpoint}"
        try:
            response = self._session.request(
                method=method,
                url=url,
                json=json_body,
                timeout=self.timeout,
            )
        except requests.Timeout as exc:
            raise ServerUnavailableError(
                f"Timed out waiting for LibreTranslate server at {self.base_url}."
            ) from exc
        except requests.ConnectionError as exc:
            raise ServerUnavailableError(
                f"LibreTranslate server is not reachable at {self.base_url}."
            ) from exc
        except requests.RequestException as exc:
            raise ServerUnavailableError(
                f"Request to LibreTranslate server failed: {exc}"
            ) from exc

        self._raise_for_status(response)
        return self._parse_json(response)

    def _raise_for_status(self, response: requests.Response) -> None:
        if 200 <= response.status_code < 300:
            return
        detail = ""
        try:
            payload = response.json()
            if isinstance(payload, dict) and payload.get("error"):
                detail = str(payload["error"])
        except ValueError:
            detail = response.text.strip()[:200]

        message = (
            f"LibreTranslate API returned HTTP {response.status_code}"
            + (f": {detail}" if detail else ".")
        )
        raise TranslationAPIError(message, status_code=response.status_code)

    @staticmethod
    def _parse_json(response: requests.Response) -> Any:
        try:
            return response.json()
        except ValueError as exc:
            raise TranslationAPIError(
                f"LibreTranslate server returned invalid JSON (HTTP {response.status_code}).",
                status_code=response.status_code,
            ) from exc
