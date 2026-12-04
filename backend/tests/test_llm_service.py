
import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock
import pytest
from unittest.mock import AsyncMock, Mock
from app.schemas.ai_schemas import TestCaseGenerationResponse
from app.services.llm_service import LLMService


# Creates an isolated LLM service with a mocked Gemini response.
def create_mock_service(mock_response):
    service = LLMService.__new__(LLMService)
    service.llm = SimpleNamespace(
        ainvoke=AsyncMock(return_value=mock_response)
    )
    return service


# Verifies that a normal string response is returned correctly.
def test_generate_response_returns_string():
    service = create_mock_service(
        SimpleNamespace(content="Hello from Gemini")
    )

    result = asyncio.run(
        service.generate_response("Say hello")
    )

    assert result == "Hello from Gemini"
    assert isinstance(result, str)


# Verifies that multiple text blocks are combined into one response.
def test_generate_response_extracts_text_blocks():
    service = create_mock_service(
        SimpleNamespace(
            content=[
                {"type": "text", "text": "Hello"},
                {"type": "text", "text": "from Gemini"},
            ]
        )
    )

    result = asyncio.run(
        service.generate_response("Say hello")
    )

    assert result == "Hello\nfrom Gemini"


# Verifies that errors from the LLM service are propagated correctly.
def test_generate_response_propagates_errors():
    service = create_mock_service(None)
    service.llm.ainvoke.side_effect = RuntimeError("Gemini unavailable")

    with pytest.raises(RuntimeError, match="Gemini unavailable"):
        asyncio.run(
            service.generate_response("Say hello")
        )

# Verifies that LangChain returns the expected Pydantic structured output.
def test_generate_test_cases_returns_structured_response():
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

    service = LLMService.__new__(LLMService)
    service.llm = Mock()

    structured_llm = Mock()
    structured_llm.ainvoke = AsyncMock(return_value=expected_response)

    service.llm.with_structured_output.return_value = structured_llm

    result = asyncio.run(
        service.generate_test_cases("Generate login test cases")
    )

    assert isinstance(result, TestCaseGenerationResponse)
    assert result == expected_response

    service.llm.with_structured_output.assert_called_once_with(
        TestCaseGenerationResponse
    )


    assert isinstance(result, TestCaseGenerationResponse)
    assert result == expected_response

    service.llm.with_structured_output.assert_called_once_with(
        TestCaseGenerationResponse
    )
