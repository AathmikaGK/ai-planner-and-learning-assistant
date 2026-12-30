"""Live check of the Google key and models. Skipped when no key is set."""
import os
from pathlib import Path

import httpx
import pytest
from dotenv import dotenv_values

BACKEND = Path(__file__).resolve().parent.parent
KEY = (
    os.getenv("GOOGLE_API_KEY")
    or dotenv_values(BACKEND / ".env").get("GOOGLE_API_KEY")
    or dotenv_values(BACKEND.parent / ".env").get("GOOGLE_API_KEY")
)


@pytest.mark.skipif(not KEY, reason="GOOGLE_API_KEY is not set")
@pytest.mark.parametrize("model", ["gemini-3.5-flash-lite", "gemini-embedding-001"])
def test_google_key_and_model(model):
    response = httpx.get(
        f"https://generativelanguage.googleapis.com/v1beta/models/{model}",
        headers={"x-goog-api-key": KEY},
        timeout=20,
    )
    assert response.status_code == 200, f"Google answered {response.status_code} for {model}"
