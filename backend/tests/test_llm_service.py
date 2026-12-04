
import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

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
