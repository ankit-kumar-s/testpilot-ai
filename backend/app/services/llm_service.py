
import asyncio

from langchain_google_genai import ChatGoogleGenerativeAI
from pydantic import BaseModel
from app.core.config import settings
from app.schemas.ai_schemas import TestCaseGenerationResponse
from unittest.mock import AsyncMock, Mock
from app.schemas.ai_schemas import TestCaseGenerationResponse


class LLMService:

    def __init__(self):
        self.llm = ChatGoogleGenerativeAI(
            model=settings.GEMINI_MODEL,
            google_api_key=settings.GOOGLE_API_KEY,
            max_retries=2,
            timeout=60,
        )

    async def generate_response(self, prompt: str) -> str:
        response = await self.llm.ainvoke(prompt)

        # Extract text from Gemini's response blocks.
        if isinstance(response.content, str):
            return response.content

        return "\n".join(
            block["text"]
            for block in response.content
            if isinstance(block, dict) and block.get("type") == "text"
        )

    
    # Generates test cases using LangChain's Pydantic structured output.
    async def generate_test_cases(
        self, prompt: str
    ) -> TestCaseGenerationResponse:

        structured_llm = self.llm.with_structured_output(
            TestCaseGenerationResponse
        )

        return await structured_llm.ainvoke(prompt)

    




