import streamlit as st
import httpx

st.set_page_config(
    page_title="TestPilot AI",
    page_icon="🧪",
    layout="wide",
)

#tells Streamlit where the FastAPI application is running.
API_URL = "http://127.0.0.1:8000"

st.title("TestPilot AI")
st.subheader("AI-powered Quality Engineering Platform")

st.success("Dashboard is running.")

st.markdown("### Backend Connection")

#send GET request to the FastAPI backend's health check endpoint to verify the connection and retrieve the backend status and version.
try:
    response = httpx.get(
        f"{API_URL}/health",
        timeout=5.0
    )

    response.raise_for_status()
    backend_data = response.json()

    st.success("Backend connected successfully!")

    col1, col2 = st.columns(2)

    with col1:
        st.metric("Backend Status", backend_data["status"])

    with col2:
        st.metric("Application Version", backend_data["version"])

except httpx.HTTPError as error:
    st.error(f"Backend connection failed: {error}")

st.divider()

st.markdown("### Platform Modules")

st.markdown("""
1. AI Test Case Generator
2. RAG Knowledge Assistant
3. Document Management
4. Playwright Test Execution
5. MCP Tool Explorer
6. AI Failure Analysis
7. Bug Report Generator
8. DeepEval Evaluation
""")