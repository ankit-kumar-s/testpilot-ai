
from unittest.mock import AsyncMock

from fastapi.testclient import TestClient

from app.main import app
from app.api.v1.routes import ai as ai_routes


client = TestClient(app)


# Verifies successful communication between the API and LLM service.
def test_chat_endpoint_success(monkeypatch):
    monkeypatch.setattr(
        ai_routes.llm_service,
        "generate_response",
        AsyncMock(return_value="Playwright is a browser automation framework."),
    )

    response = client.post(
        "/api/v1/ai/chat",
        json={"prompt": "Explain Playwright"},
    )

    assert response.status_code == 200
    assert response.json() == {
        "response": "Playwright is a browser automation framework."
    }


# Verifies that LLM failures are converted into an HTTP 502 response.
def test_chat_endpoint_handles_llm_failure(monkeypatch):
    monkeypatch.setattr(
        ai_routes.llm_service,
        "generate_response",
        AsyncMock(side_effect=RuntimeError("Gemini unavailable")),
    )

    response = client.post(
        "/api/v1/ai/chat",
        json={"prompt": "Explain Playwright"},
    )

    assert response.status_code == 502
    assert response.json()["detail"] == (
        "Unable to generate AI response. Please try again."
    )


# Verifies that invalid requests are rejected by Pydantic validation.
def test_chat_endpoint_rejects_empty_prompt():
    response = client.post(
        "/api/v1/ai/chat",
        json={"prompt": ""},
    )

    assert response.status_code == 422
