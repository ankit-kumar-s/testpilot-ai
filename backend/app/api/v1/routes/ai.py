
from fastapi import APIRouter, HTTPException
from app.schemas.ai_schemas import ChatRequest, ChatResponse
from app.services.llm_service import LLMService
import logging
from app.schemas.ai_schemas import (
    ChatRequest,
    ChatResponse,
    TestCaseGenerationRequest,
    TestCaseGenerationResponse,
)


# APIRouter helps us organize API endpoints into separate modules.
router = APIRouter()
llm_service = LLMService()
logger = logging.getLogger(__name__)

@router.post("/chat", response_model=ChatResponse)
async def chat_with_ai(request: ChatRequest):
    """
    Accepts a user prompt, sends it to the LLM service,
    and returns the AI-generated response.

    Request:
        POST /api/v1/ai/chat

    Expected JSON:
        {
            "prompt": "Explain Selenium in simple terms"
        }

    Response:
        {
            "response": "Selenium is a browser automation framework..."
        }
    """

    try:
        # Step 1: Extract the prompt from the validated request.
        user_prompt = request.prompt
        ai_response = await llm_service.generate_response(user_prompt)

        # Step 3: Wrap the generated text in our Pydantic response schema.
        # FastAPI uses this schema to validate and serialize the response.
        return ChatResponse(response=ai_response)

    except Exception:
        logger.exception("LLM request failed")

        raise HTTPException(
            status_code=502,
            detail="Unable to generate AI response. Please try again.",
        )


@router.post(
    "/test-cases",
    response_model=TestCaseGenerationResponse,
)
async def generate_test_cases(request: TestCaseGenerationRequest):
    """
    Accepts application requirements and generates structured test cases.
    """
    try:
        return await llm_service.generate_test_cases(request.prompt)

    except Exception:
        logger.exception("Test-case generation failed")
        raise HTTPException(
            status_code=502,
            detail="Unable to generate test cases. Please try again.",
        )
