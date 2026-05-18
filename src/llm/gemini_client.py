import os
import time
from typing import Any, Dict, Optional

import requests
from google.auth.transport.requests import Request
from google.oauth2 import service_account


GEMINI_API_URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
MODEL_ALIASES = {
    "gemini-flash": "gemini-2.5-flash-lite",
}


def _get_access_token() -> Optional[str]:
    credentials_path = os.getenv("GOOGLE_APPLICATION_CREDENTIALS", "")
    if not credentials_path:
        return None

    scopes = [
        "https://www.googleapis.com/auth/cloud-platform",
        "https://www.googleapis.com/auth/generative-language",
    ]
    creds = service_account.Credentials.from_service_account_file(
        credentials_path,
        scopes=scopes,
    )
    creds.refresh(Request())
    return creds.token


def _get_api_key() -> Optional[str]:
    return os.getenv("GEMINI_API_KEY", "") or None


def generate_text(prompt: str, model: str = "gemini-flash", max_tokens: int = 1200, temperature: float = 0.2) -> str:
    model = MODEL_ALIASES.get(model, model)
    url = GEMINI_API_URL.format(model=model)
    headers: Dict[str, str] = {"Content-Type": "application/json"}
    params: Dict[str, str] = {}

    api_key = _get_api_key()
    if api_key:
        params["key"] = api_key
    else:
        token = _get_access_token()
        if not token:
            raise ValueError("No Gemini authentication configured. Set GEMINI_API_KEY or GOOGLE_APPLICATION_CREDENTIALS.")
        headers["Authorization"] = f"Bearer {token}"

    payload: Dict[str, Any] = {
        "contents": [
            {
                "parts": [
                    {"text": prompt},
                ],
            },
        ],
        "generationConfig": {
            "temperature": temperature,
            "maxOutputTokens": max_tokens,
            "responseMimeType": "application/json",
        },
    }
    response = None
    for attempt in range(3):
        response = requests.post(url, headers=headers, params=params, json=payload, timeout=60)
        if response.status_code not in {429, 500, 502, 503, 504}:
            break
        if attempt < 2:
            time.sleep(2**attempt)

    if response is None:
        raise RuntimeError("Gemini request was not sent.")
    if not response.ok:
        raise RuntimeError(f"Gemini request failed with status {response.status_code}: {response.text[:500]}")
    data = response.json()
    candidates = data.get("candidates", [])
    if not candidates:
        raise RuntimeError(f"Gemini response missing candidates: {data}")
    candidate = candidates[0]
    content = candidate.get("content", {})
    parts = content.get("parts", [])
    if parts:
        text = "".join(part.get("text", "") for part in parts)
        if text:
            return text
    output = candidate.get("output") or ""
    if output:
        return output
    raise RuntimeError(f"Gemini response missing text: {data}")
