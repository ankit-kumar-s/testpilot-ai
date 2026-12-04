
from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    prompt: str = Field(
        ...,
        min_length=1,
        max_length=10000,
        description="User prompt for the AI model",
    )


class ChatResponse(BaseModel):
    response: str = Field(
        ...,
        description="Generated response from the AI model",
    )


class GeneratedTestCase(BaseModel):
    """Defines the structure of one AI-generated test case."""

    title: str = Field(description="Short test case title")
    test_type: str = Field(
        description="Positive, Negative, Boundary, or Edge"
    )
    preconditions: list[str] = Field(
        description="Conditions required before execution"
    )
    steps: list[str] = Field(
        description="Ordered steps to execute the test"
    )
    expected_result: str = Field(
        description="Expected application behavior"
    )


class TestCaseGenerationResponse(BaseModel):
    """Defines the structured response for test case generation."""

    test_cases: list[GeneratedTestCase]

class TestCaseGenerationResponse(BaseModel):
    """Defines the structured response for test case generation."""

    test_cases: list[GeneratedTestCase]

    # Prevents pytest from treating this Pydantic schema as a test class.
    __test__ = False

# Validates the user's test-case generation request.
class TestCaseGenerationRequest(BaseModel):
    prompt: str = Field(
        ...,
        min_length=10,
        max_length=10000,
        description="Application requirements for test-case generation",
    )