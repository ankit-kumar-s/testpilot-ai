
from unittest.mock import AsyncMock

from fastapi.testclient import TestClient

from app.main import app
from app.api.v1.routes import ai as ai_routes
from app.schemas.ai_schemas import TestCaseGenerationResponse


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


# Verifies that invalid chat requests are rejected.
def test_chat_endpoint_rejects_empty_prompt():
    response = client.post(
        "/api/v1/ai/chat",
        json={"prompt": ""},
    )

    assert response.status_code == 422


# Verifies successful structured test-case generation through the API.
def test_test_case_endpoint_success(monkeypatch):
    expected_response = TestCaseGenerationResponse(
        test_cases=[
            {
                "title": "Verify valid login",
                "test_type": "Positive",
                "preconditions": ["User has a valid account"],
                "steps": ["Open login page", "Enter valid credentials"],
                "expected_result": "User logs in successfully",
            }
        ]
    )

    monkeypatch.setattr(
        ai_routes.llm_service,
        "generate_test_cases",
        AsyncMock(return_value=expected_response),
    )

    response = client.post(
        "/api/v1/ai/test-cases",
        json={"prompt": "Generate test cases for a login page"},
    )

    assert response.status_code == 200
    assert response.json() == expected_response.model_dump()


# Verifies that test-case generation failures return HTTP 502.
def test_test_case_endpoint_handles_llm_failure(monkeypatch):
    monkeypatch.setattr(
        ai_routes.llm_service,
        "generate_test_cases",
        AsyncMock(side_effect=RuntimeError("Gemini unavailable")),
    )

    response = client.post(
        "/api/v1/ai/test-cases",
        json={"prompt": "Generate test cases for a login page"},
    )

    assert response.status_code == 502
    assert response.json()["detail"] == (
        "Unable to generate test cases. Please try again."
    )


# Verifies that prompts shorter than the minimum length are rejected.
def test_test_case_endpoint_rejects_short_prompt():
    response = client.post(
        "/api/v1/ai/test-cases",
        json={"prompt": "login"},
    )

    assert response.status_code == 422
