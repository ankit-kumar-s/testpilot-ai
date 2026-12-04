
import asyncio
import json
from pathlib import Path

import httpx
import streamlit as st
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client


# Central configuration for backend, MCP and document uploads.
API_URL = "http://127.0.0.1:8000"
MCP_URL = "http://127.0.0.1:8001/mcp"
MAX_FILE_SIZE = 10 * 1024 * 1024

PAGES = [
    "Overview",
    "AI Test Case Generator",
    "RAG Knowledge Assistant",
    "Document Management",
    "Playwright Test Execution",
    "MCP Tool Explorer",
    "Failure Analysis",
    "Bug Report Generator",
]

st.set_page_config(
    page_title="TestPilot AI",
    page_icon="🧪",
    layout="wide",
    initial_sidebar_state="expanded",
)


# Applies shared styling to maintain a consistent dashboard layout.

# Applies the shared visual theme across the dashboard.
st.markdown(
    """
    <style>
        :root {
            --tp-bg: #0b1020;
            --tp-surface: #141b2d;
            --tp-border: #27334a;
            --tp-accent: #7c83ff;
            --tp-text: #eef2ff;
            --tp-muted: #9ba8c2;
        }

        .stApp {
            background: var(--tp-bg);
            color: var(--tp-text);
        }

        [data-testid="stHeader"] {
            background: rgba(11, 16, 32, 0.9);
        }

        .block-container {
            max-width: 1500px;
            padding-top: 2rem;
            padding-bottom: 3rem;
        }

        [data-testid="stSidebar"] {
            background: #101729;
            border-right: 1px solid var(--tp-border);
        }

        [data-testid="stSidebar"] h1 {
            color: var(--tp-text);
            font-weight: 750;
        }

        [data-testid="stSidebar"] p {
            color: var(--tp-muted);
        }

        h1, h2, h3 {
            color: var(--tp-text);
            letter-spacing: -0.4px;
        }

        [data-testid="stMetric"] {
            background: var(--tp-surface);
            border: 1px solid var(--tp-border);
            border-radius: 14px;
            padding: 18px;
        }

        [data-testid="stMetricLabel"] {
            color: var(--tp-muted);
        }

        [data-testid="stMetricValue"] {
            color: var(--tp-text);
            font-weight: 700;
        }

        div[data-testid="stVerticalBlockBorderWrapper"] {
            background: var(--tp-surface);
            border-color: var(--tp-border);
            border-radius: 14px;
        }

        .stButton > button {
            border-radius: 9px;
            border: 1px solid var(--tp-accent);
            font-weight: 650;
            transition: all 0.2s ease;
        }

        .stButton > button[kind="primary"] {
            background: var(--tp-accent);
            color: white;
        }

        .stButton > button:hover {
            border-color: #a5aaff;
            color: white;
        }

        [data-testid="stDataFrame"] {
            border: 1px solid var(--tp-border);
            border-radius: 12px;
            overflow: hidden;
        }

        [data-testid="stExpander"] {
            border: 1px solid var(--tp-border);
            border-radius: 10px;
        }

        div[data-baseweb="input"],
        div[data-baseweb="textarea"],
        div[data-baseweb="select"] {
            border-radius: 9px;
        }

        hr {
            border-color: var(--tp-border);
        }

        #MainMenu,
        footer {
            visibility: hidden;
        }
    </style>
    """,
    unsafe_allow_html=True,
)



# Handles backend HTTP requests with consistent error reporting.
def api_request(method, endpoint, **kwargs):
    response = httpx.request(
        method,
        f"{API_URL}{endpoint}",
        timeout=120.0,
        **kwargs,
    )
    response.raise_for_status()
    return response.json()


# Converts MCP text responses into Python data where possible.

def parse_mcp_result(result):
    parsed = []

    for item in getattr(result, "content", []):
        if hasattr(item, "text"):
            response_text = item.text

            try:
                parsed.append(json.loads(response_text))
            except json.JSONDecodeError:
                parsed.append(response_text)
        else:
            parsed.append(str(item))

    if getattr(result, "isError", False):
        return {
            "status": "error",
            "message": parsed,
        }

    if len(parsed) == 1:
        return parsed[0]

    return parsed



# Connects to the existing MCP server and executes one requested operation.
async def mcp_operation(operation, tool_name=None, arguments=None):
    async with streamable_http_client(MCP_URL) as (
        read_stream,
        write_stream,
    ):
        async with ClientSession(read_stream, write_stream) as session:
            await session.initialize()

            if operation == "list":
                result = await session.list_tools()
                return result.tools

            if operation == "call":
                result = await session.call_tool(
                    tool_name,
                    arguments or {},
                )
                return parse_mcp_result(result)

            raise ValueError("Unsupported MCP operation.")


# Provides a synchronous interface for Streamlit page interactions.
def run_mcp(operation, tool_name=None, arguments=None):
    return asyncio.run(
        mcp_operation(operation, tool_name, arguments)
    )


# Loads the registered documents from the backend.
def load_documents():
    return api_request("GET", "/api/v1/documents/list").get(
        "documents", []
    )


# Renders the application branding and navigation menu.
with st.sidebar:
    st.title("🧪 TestPilot AI")
    st.caption("AI-powered Quality Engineering")
    st.divider()

    selected_page = st.radio(
        "NAVIGATION",
        PAGES,
        label_visibility="visible",
    )

    st.divider()
    st.caption("TestPilot AI · MVP")


st.title(selected_page)


# Displays platform health and available dashboard modules.

# Displays live platform health, document statistics and available modules.
if selected_page == "Overview":
    st.subheader("Quality Engineering Dashboard")
    st.write(
        "Your central workspace for AI-powered test generation, "
        "requirement analysis and browser automation."
    )

    # Retrieves actual backend health information.
    backend_status = "Unavailable"
    backend_version = "N/A"
    database_status = "Unavailable"
    vector_status = "Unavailable"

    try:
        health = api_request("GET", "/health")
        backend_status = health.get("status", "unknown")
        backend_version = health.get("version", "unknown")
    except httpx.HTTPError:
        pass

    try:
        database = api_request("GET", "/health/database")
        database_status = database.get("status", "unknown")
    except httpx.HTTPError:
        pass

    try:
        vector = api_request("GET", "/health/vector")
        vector_status = vector.get("status", "unknown")
    except httpx.HTTPError:
        pass

    # Retrieves actual document and indexed chunk counts.
    documents = []
    document_error = None

    try:
        documents = load_documents()
    except httpx.HTTPError as error:
        document_error = str(error)

    total_documents = len(documents)
    total_chunks = sum(
        int(document.get("total_chunks", 0) or 0)
        for document in documents
    )

    st.caption("LIVE PLATFORM STATUS")

    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Backend", backend_status.upper())
    col2.metric("Database", database_status.upper())
    col3.metric("Documents", total_documents)
    col4.metric("Indexed Chunks", total_chunks)

    st.caption(
        f"Application version: {backend_version} "
        f"| Vector database: {vector_status.upper()}"
    )

    if document_error:
        st.warning("Document statistics are currently unavailable.")

    st.divider()

    # Presents the existing application modules.
    st.subheader("Platform Modules")

    module_descriptions = {
        "AI Test Case Generator":
            "Generate structured positive, negative and edge test cases.",
        "RAG Knowledge Assistant":
            "Ask questions using retrieved requirement document context.",
        "Document Management":
            "Upload and manage PDF, TXT and Markdown requirements.",
        "Playwright Test Execution":
            "Execute the approved SauceDemo browser workflow.",
        "MCP Tool Explorer":
            "Inspect and invoke the seven registered MCP tools.",
        "Failure Analysis":
            "Review available browser execution failure evidence.",
        "Bug Report Generator":
            "Create structured bug report drafts.",
    }

    columns = st.columns(3)

    for index, page in enumerate(PAGES[1:]):
        with columns[index % 3]:
            with st.container(border=True):
                st.markdown(f"**{page}**")
                st.caption(module_descriptions.get(page, ""))

    st.divider()

    # Displays the actual uploaded document inventory.
    st.subheader("Recent Requirement Documents")

    if documents:
        st.dataframe(
            [
                {
                    "Document": document.get("filename", "Unknown"),
                    "Document ID": document.get("document_id", "N/A"),
                    "Indexed Chunks": document.get("total_chunks", 0),
                }
                for document in documents[:5]
            ],
            use_container_width=True,
            hide_index=True,
        )
    else:
        st.info("No requirement documents have been uploaded yet.")

    if st.button("Refresh Dashboard"):
        st.rerun()



# Generates structured test cases from application requirements.
elif selected_page == "AI Test Case Generator":
    st.subheader("Generate Test Cases")
    st.write(
        "Convert application requirements into structured "
        "positive, negative, boundary and edge test cases."
    )

    requirements = st.text_area(
        "Application Requirements",
        placeholder="Enter your application requirements...",
        height=180,
    )

    if st.button("Generate Test Cases", type="primary"):
        if len(requirements.strip()) < 10:
            st.warning("Please enter at least 10 characters.")
        else:
            with st.spinner("Generating test cases..."):
                try:
                    result = api_request(
                        "POST",
                        "/api/v1/ai/test-cases",
                        json={"prompt": requirements},
                    )

                    test_cases = result.get("test_cases", [])
                    st.success(
                        f"Successfully generated {len(test_cases)} test cases."
                    )

                    for index, test_case in enumerate(
                        test_cases, start=1
                    ):
                        with st.expander(
                            f"{index}. {test_case.get('title', 'Test Case')}"
                        ):
                            st.write(
                                f"**Test Type:** "
                                f"{test_case.get('test_type', 'N/A')}"
                            )
                            st.markdown("**Preconditions**")
                            for condition in test_case.get(
                                "preconditions", []
                            ):
                                st.write(f"- {condition}")

                            st.markdown("**Execution Steps**")
                            for step_number, step in enumerate(
                                test_case.get("steps", []), start=1
                            ):
                                st.write(f"{step_number}. {step}")

                            st.markdown("**Expected Result**")
                            st.write(
                                test_case.get("expected_result", "N/A")
                            )

                    st.download_button(
                        "Download Test Cases",
                        data=json.dumps(test_cases, indent=4),
                        file_name="test_cases.json",
                        mime="application/json",
                    )

                except httpx.HTTPError as error:
                    st.error(f"Test-case generation failed: {error}")


# Answers requirement questions using retrieved document context.
elif selected_page == "RAG Knowledge Assistant":
    st.subheader("Ask Your Requirements")
    st.write(
        "Ask questions about uploaded requirement documents. "
        "Answers are generated using retrieved document context."
    )

    try:
        documents = load_documents()
        document_options = {
            "All Documents": None
        }

        for document in documents:
            filename = document.get("filename", "Unknown")
            document_id = document.get("document_id", "")
            label = f"{filename} ({document_id[:8]})"
            document_options[label] = document_id

        selected_document = st.selectbox(
            "Search Scope",
            list(document_options.keys()),
        )

    except httpx.HTTPError as error:
        documents = []
        document_options = {"All Documents": None}
        selected_document = "All Documents"
        st.warning(f"Could not load document list: {error}")

    question = st.text_area(
        "Your Question",
        placeholder="Example: What happens after five failed login attempts?",
        height=110,
    )

    top_k = st.slider(
        "Number of context chunks to retrieve",
        min_value=1,
        max_value=10,
        value=5,
    )

    if st.button("Ask TestPilot AI", type="primary"):
        if len(question.strip()) < 3:
            st.warning("Please enter a valid question.")
        elif document_options[selected_document] is not None:
            st.info(
                "Document-specific filtering is not supported by the "
                "current RAG API. Select All Documents to continue."
            )
        else:
            with st.spinner("Searching documents and generating an answer..."):
                try:
                    result = api_request(
                        "POST",
                        "/api/v1/rag/ask",
                        json={
                            "question": question,
                            "top_k": top_k,
                        },
                    )

                    st.session_state["last_rag_result"] = result
                    st.success("Answer generated successfully!")

                except httpx.HTTPError as error:
                    st.error(f"RAG request failed: {error}")

    if "last_rag_result" in st.session_state:
        result = st.session_state["last_rag_result"]

        st.divider()
        st.subheader("Answer")
        st.markdown(result.get("answer", "No answer returned."))

        citations = result.get("citations", [])

        if citations:
            st.subheader("Source References")

            for index, citation in enumerate(citations, start=1):
                with st.expander(f"Source {index}"):
                    st.write(f"**Filename:** {citation.get('source', 'N/A')}")
                    st.write(f"**Page:** {citation.get('page') or 'N/A'}")
                    st.write(
                        f"**Chunk Index:** "
                        f"{citation.get('chunk_index', 'N/A')}"
                    )
                    st.write(
                        f"**Document ID:** "
                        f"{citation.get('document_id', 'N/A')}"
                    )
        else:
            st.info("No source references were returned.")


# Uploads requirement documents and displays the stored document inventory.
elif selected_page == "Document Management":
    st.subheader("Document Management")
    st.write(
        "Upload PDF, TXT and Markdown requirements documents "
        "for RAG ingestion."
    )

    uploaded_file = st.file_uploader(
        "Choose a requirement document",
        type=["pdf", "txt", "md"],
    )

    if uploaded_file:
        st.info(
            f"Selected file: {uploaded_file.name} "
            f"({uploaded_file.size / 1024:.2f} KB)"
        )

        if st.button("Upload and Process Document", type="primary"):
            if uploaded_file.size == 0:
                st.error("The selected file is empty.")
            elif uploaded_file.size > MAX_FILE_SIZE:
                st.error("File size exceeds the 10 MB limit.")
            else:
                with st.spinner("Processing requirement document..."):
                    try:
                        result = api_request(
                            "POST",
                            "/api/v1/documents/upload",
                            files={
                                "file": (
                                    uploaded_file.name,
                                    uploaded_file.getvalue(),
                                    uploaded_file.type
                                    or "application/octet-stream",
                                )
                            },
                            timeout=180.0,
                        )

                        st.success("Document processed successfully!")

                        col1, col2, col3 = st.columns(3)
                        col1.metric(
                            "Processing Status",
                            result.get("status", "success"),
                        )
                        col2.metric(
                            "Total Chunks",
                            result.get("total_chunks", 0),
                        )
                        col3.metric(
                            "Document ID",
                            result.get("document_id", "N/A")[:8],
                        )

                    except httpx.HTTPError as error:
                        st.error(f"Document upload failed: {error}")

    st.divider()
    st.subheader("Uploaded Documents")

    if st.button("Refresh Document List"):
        st.session_state.pop("document_inventory", None)

    try:
        document_inventory = load_documents()

        if not document_inventory:
            st.info("No uploaded documents found.")
        else:
            st.dataframe(
                [
                    {
                        "Filename": doc.get("filename", "N/A"),
                        "Document ID": doc.get("document_id", "N/A"),
                        "Total Chunks": doc.get("total_chunks", 0),
                    }
                    for doc in document_inventory
                ],
                use_container_width=True,
            )

    except httpx.HTTPError as error:
        st.error(f"Unable to retrieve documents: {error}")


# Executes the approved SauceDemo workflow through the MCP server.
elif selected_page == "Playwright Test Execution":
    st.subheader("Playwright Test Execution")
    st.write(
        "Execute the currently supported approved browser workflow "
        "through the TestPilot MCP server."
    )

    st.info(
        "MVP support: SauceDemo login using the predefined "
        "sauce_demo_login scenario."
    )

    if st.button("Execute SauceDemo Login Test", type="primary"):
        with st.spinner("Launching Chromium and executing the test..."):
            try:
                result = run_mcp(
                    "call",
                    "execute_playwright_test",
                    {
                        "test_case": json.dumps(
                            {"scenario": "sauce_demo_login"}
                        )
                    },
                )

                st.session_state["last_execution"] = result

            except Exception as error:
                st.error(f"Playwright execution failed: {error}")

    result = st.session_state.get("last_execution")

    if result:
        status = result.get("status", "unknown")
        if status == "passed":
            st.success("Browser test passed!")
        else:
            st.error(f"Browser test status: {status}")

        col1, col2 = st.columns(2)
        col1.metric("Execution Status", status.upper())
        col2.metric(
            "Duration",
            f"{result.get('duration_seconds', 0)} seconds",
        )

        st.write(f"**Execution ID:** {result.get('execution_id', 'N/A')}")
        st.write(f"**Result:** {result.get('message', 'N/A')}")

        st.json(result)


# Lists the available MCP tools and allows manual tool invocation.
elif selected_page == "MCP Tool Explorer":
    st.subheader("MCP Tool Explorer")
    st.write(
        "Inspect and invoke tools exposed by the TestPilot AI MCP server."
    )

    if st.button("Load MCP Tools", type="primary"):
     with st.spinner("Connecting to MCP server..."):
        try:
            tools = run_mcp("list")

            st.session_state["mcp_tools"] = [
                {
                    "name": tool.name,
                    "description": tool.description,
                    "input_schema": tool.input_schema,
                }
                for tool in tools
            ]

            st.success(f"Loaded {len(tools)} MCP tools.")

        except Exception as error:
            st.error(f"MCP connection failed: {type(error).__name__}")
            st.exception(error)

    tools = st.session_state.get("mcp_tools", [])

    if tools:
        selected_tool_name = st.selectbox(
            "Select MCP Tool",
            [tool["name"] for tool in tools],
        )

        selected_tool = next(
            tool for tool in tools
            if tool["name"] == selected_tool_name
        )

        st.write(selected_tool["description"])
        st.json(selected_tool["input_schema"])

        arguments_text = st.text_area(
            "Tool Arguments (JSON)",
            value="{}",
            height=150,
        )

        if st.button("Execute MCP Tool"):
            try:
                arguments = json.loads(arguments_text)

                with st.spinner("Executing MCP tool..."):
                    result = run_mcp(
                        "call",
                        selected_tool_name,
                        arguments,
                    )

                st.success("MCP tool executed successfully.")
                st.json(result)

            except json.JSONDecodeError:
                st.error("Please provide valid JSON arguments.")
            except Exception as error:
                st.error(f"MCP tool execution failed: {error}")


# Displays the latest browser execution and available failure evidence.
elif selected_page == "Failure Analysis":
    st.subheader("Failure Analysis")
    st.write(
        "Review the latest browser execution result and inspect "
        "failure evidence when available."
    )

    result = st.session_state.get("last_execution")

    if not result:
        st.info("No browser execution is available. Run a Playwright test first.")
    else:
        st.write(f"**Execution ID:** {result.get('execution_id', 'N/A')}")
        st.write(f"**Status:** {result.get('status', 'unknown')}")
        st.write(f"**Message:** {result.get('message', 'N/A')}")
        st.write(
            f"**Duration:** {result.get('duration_seconds', 0)} seconds"
        )

        if result.get("status") == "failed":
            try:
                screenshot = run_mcp(
                    "call",
                    "capture_screenshot",
                    {"test_id": result["execution_id"]},
                )

                screenshot_path = screenshot.get("screenshot_path")

                if screenshot_path and Path(screenshot_path).exists():
                    st.image(
                        screenshot_path,
                        caption="Failure screenshot",
                        use_container_width=True,
                    )
                else:
                    st.info("No screenshot is available for this failure.")

            except Exception as error:
                st.warning(f"Could not retrieve screenshot: {error}")
        else:
            st.success("The latest browser execution passed.")


# Generates a structured bug report through the MCP server.
elif selected_page == "Bug Report Generator":
    st.subheader("Bug Report Generator")
    st.write(
        "Create a structured bug report from observed application behavior."
    )

    title = st.text_input("Bug Title")
    description = st.text_area("Bug Description")
    steps_text = st.text_area(
        "Steps to Reproduce",
        placeholder="Enter one step per line.",
    )
    expected_result = st.text_area("Expected Result")
    actual_result = st.text_area("Actual Result")

    severity = st.selectbox(
        "Severity",
        ["low", "medium", "high", "critical"],
        index=1,
    )

    if st.button("Generate Bug Report", type="primary"):
        if not all(
            value.strip()
            for value in [
                title,
                description,
                steps_text,
                expected_result,
                actual_result,
            ]
        ):
            st.warning("Please complete all bug report fields.")
        else:
            try:
                result = run_mcp(
                    "call",
                    "generate_bug_report",
                    {
                        "title": title,
                        "description": description,
                        "steps": [
                            step.strip()
                            for step in steps_text.splitlines()
                            if step.strip()
                        ],
                        "expected_result": expected_result,
                        "actual_result": actual_result,
                        "severity": severity,
                    },
                )

                st.session_state["last_bug_report"] = result
                st.success("Bug report generated successfully.")

            except Exception as error:
                st.error(f"Bug report generation failed: {error}")

    bug_report = st.session_state.get("last_bug_report")

    if bug_report:
        st.subheader("Generated Bug Report")
        st.json(bug_report)

        st.download_button(
            "Download Bug Report",
            data=json.dumps(bug_report, indent=4),
            file_name="testpilot_bug_report.json",
            mime="application/json",
        )
