
from mcp.server import MCPServer

from app.database.connection import SessionLocal
from app.services.llm_service import LLMService
from app.services.rag_service import RAGService


mcp = MCPServer("TestPilot AI")

llm_service = LLMService()
rag_service = RAGService()


# Generates structured test cases from QA requirements.
@mcp.tool()
async def generate_test_cases(requirements: str) -> dict:
    """Generate structured positive, negative and edge test cases."""
    if len(requirements.strip()) < 10:
        return {"status": "error", "message": "Requirements are too short."}

    result = await llm_service.generate_test_cases(requirements)
    return result.model_dump()


# Searches uploaded QA documents using hybrid retrieval.
@mcp.tool()
def search_qa_documents(query: str, top_k: int = 5) -> dict:
    """Search uploaded QA documents and return relevant chunks."""
    if not query.strip():
        return {"status": "error", "message": "Query cannot be empty."}

    db = SessionLocal()
    try:
        documents = rag_service.retrieve_context(
            db=db,
            question=query,
            top_k=max(1, min(top_k, 10)),
        )

        return {
            "results": [
                {
                    "content": doc.page_content,
                    "source": doc.metadata.get("source"),
                    "document_id": doc.metadata.get("document_id"),
                    "chunk_index": doc.metadata.get("chunk_index"),
                }
                for doc in documents
            ]
        }
    finally:
        db.close()


# Retrieves full context for a QA question.
@mcp.tool()
def retrieve_document_context(question: str, top_k: int = 5) -> dict:
    """Retrieve relevant document context for a QA question."""
    if not question.strip():
        return {"status": "error", "message": "Question cannot be empty."}

    db = SessionLocal()
    try:
        documents = rag_service.retrieve_context(
            db=db,
            question=question,
            top_k=max(1, min(top_k, 10)),
        )

        return {
            "context": [
                {
                    "content": doc.page_content,
                    "metadata": doc.metadata,
                }
                for doc in documents
            ]
        }
    finally:
        db.close()


# Executes an approved browser test workflow.
@mcp.tool()
def execute_playwright_test(test_case: str) -> dict:
    """Execute an approved Playwright test. Browser integration is Phase 5."""
    return {
        "status": "not_implemented",
        "message": "Playwright execution will be connected in Phase 5.",
        "test_case": test_case,
    }


# Captures a browser screenshot.
@mcp.tool()
def capture_screenshot(test_id: str) -> dict:
    """Capture a screenshot for a browser test execution."""
    return {
        "status": "not_implemented",
        "message": "Screenshot capture will be connected in Phase 5.",
        "test_id": test_id,
    }


# Retrieves browser test execution results.
@mcp.tool()
def get_test_execution_results(test_id: str) -> dict:
    """Retrieve execution results for a browser test."""
    return {
        "status": "not_implemented",
        "message": "Execution result storage will be connected in Phase 5.",
        "test_id": test_id,
    }


# Creates a structured bug report from observed test failure details.
@mcp.tool()
def generate_bug_report(
    title: str,
    description: str,
    steps: list[str],
    expected_result: str,
    actual_result: str,
    severity: str = "medium",
) -> dict:
    """Generate a structured bug report from test failure details."""
    allowed_severities = {"low", "medium", "high", "critical"}

    if severity.lower() not in allowed_severities:
        return {
            "status": "error",
            "message": "Severity must be low, medium, high or critical.",
        }

    return {
        "title": title,
        "description": description,
        "steps_to_reproduce": steps,
        "expected_result": expected_result,
        "actual_result": actual_result,
        "severity": severity.lower(),
        "status": "draft",
    }


if __name__ == "__main__":
    mcp.run(
        transport="streamable-http",
        host="127.0.0.1",
        port=8001,
    )
