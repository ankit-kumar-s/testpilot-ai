import asyncio
import json
from html import escape
from pathlib import Path

import httpx
import streamlit as st
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client


# =============================================================================
# CONFIGURATION
# =============================================================================
API_URL = "http://127.0.0.1:8000"
MCP_URL = "http://127.0.0.1:8001/mcp"
MAX_FILE_SIZE = 10 * 1024 * 1024

# name: (icon, group, subtitle, overview card description)
PAGE_META = {
    "Overview": ("🏠", "Overview", "Live health of your quality engineering platform", ""),
    "AI Test Case Generator": (
        "✨", "AI Workspace", "Turn requirements into structured test coverage",
        "Create positive, negative, boundary and edge cases from requirements.",
    ),
    "RAG Knowledge Assistant": (
        "🔎", "Knowledge", "Get grounded answers from your indexed requirements",
        "Ask questions answered from the documents you have indexed.",
    ),
    "Document Management": (
        "📚", "Knowledge", "Manage the source documents behind your knowledge base",
        "Upload and review the files used by the knowledge assistant.",
    ),
    "Playwright Test Execution": (
        "▶️", "Automation", "Run the approved browser workflow and inspect the outcome",
        "Run the supported SauceDemo login workflow through MCP.",
    ),
    "MCP Tool Explorer": (
        "🧩", "Integrations", "Inspect and invoke the tools exposed by your MCP server",
        "Browse registered tools and call them with JSON arguments.",
    ),
    "Failure Analysis": (
        "🩺", "Automation", "Review the latest execution and its failure evidence",
        "Inspect the latest browser run and its failure screenshot.",
    ),
    "Bug Report Generator": (
        "🐞", "Quality", "Turn observed behaviour into a structured defect draft",
        "Draft a defect with reproduction steps and severity.",
    ),
}
PAGES = list(PAGE_META)

st.set_page_config(
    page_title="TestPilot AI | Quality Engineering",
    page_icon="🧪",
    layout="wide",
    initial_sidebar_state="expanded",
)


# =============================================================================
# STYLES
# =============================================================================
st.markdown(
    """
    <style>
    :root {
        --bg: #0a0f1f;
        --surface: #111a30;
        --surface-2: #17223d;
        --border: #26345a;
        --text: #eef2ff;
        --muted: #9aa7c7;
        --primary: #6d7cff;
        --primary-2: #22c3e6;
        --good: #3ddc97;
        --bad: #ff6b81;
        --warn: #ffc857;
    }
    .stApp {
        background:
            radial-gradient(900px 420px at 85% -10%, rgba(109,124,255,.16), transparent 70%),
            var(--bg);
        color: var(--text);
    }
    [data-testid="stHeader"] { background: transparent; }
    .block-container { max-width: 1320px; padding: 2.4rem 2.5rem 4rem; }
    h1, h2, h3, h4 { color: var(--text) !important; letter-spacing: -.02em; }
    p, li, label { color: #ccd5ee; }
    [data-testid="stCaptionContainer"] p { color: var(--muted); }

    /* Sidebar */
    [data-testid="stSidebar"] { background: #0d1428; border-right: 1px solid var(--border); }
    [data-testid="stSidebar"] [role="radiogroup"] { gap: .2rem; }
    [data-testid="stSidebar"] [role="radiogroup"] label {
        width: 100%; padding: .55rem .7rem; border-radius: 10px; border: 1px solid transparent;
    }
    [data-testid="stSidebar"] [role="radiogroup"] label:hover { background: var(--surface); }
    [data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) {
        background: var(--surface-2); border-color: var(--primary);
    }
    .tp-brand { display:flex; align-items:center; gap:.75rem; margin-bottom:1.2rem; }
    .tp-logo {
        width:44px; height:44px; border-radius:12px; display:flex; align-items:center;
        justify-content:center; font-size:1.35rem;
        background:linear-gradient(135deg, var(--primary), var(--primary-2));
    }
    .tp-brand b { color:var(--text); font-size:1.15rem; display:block; }
    .tp-brand span { color:var(--muted); font-size:.75rem; }

    /* Page header */
    .tp-hero {
        border:1px solid var(--border); border-radius:18px; padding:1.4rem 1.6rem;
        margin-bottom:1.6rem;
        background:linear-gradient(120deg, rgba(109,124,255,.2), rgba(34,195,230,.07) 60%, transparent);
    }
    .tp-group {
        color:var(--primary-2); font-size:.72rem; font-weight:700;
        letter-spacing:.14em; text-transform:uppercase;
    }
    .tp-title { color:var(--text); font-size:1.9rem; font-weight:800; margin:.25rem 0; }
    .tp-subtitle { color:var(--muted); font-size:.95rem; }

    /* Status cards and badges */
    .tp-stat {
        background:var(--surface); border:1px solid var(--border);
        border-radius:14px; padding:1rem 1.1rem; margin-bottom:.6rem;
    }
    .tp-stat-label { color:var(--muted); font-size:.74rem; font-weight:700; text-transform:uppercase; }
    .tp-stat-value { color:var(--text); font-size:1.4rem; font-weight:800; margin-top:.35rem; overflow-wrap:anywhere; }
    .tp-dot { display:inline-block; width:9px; height:9px; border-radius:50%; margin-right:.5rem; }
    .tp-good { background:var(--good); } .tp-bad { background:var(--bad); } .tp-warn { background:var(--warn); }
    .tp-badge {
        display:inline-block; padding:.18rem .65rem; border-radius:99px; font-size:.72rem;
        font-weight:700; text-transform:uppercase; border:1px solid var(--primary);
        background:rgba(109,124,255,.15); color:var(--text);
    }

    /* Widgets */
    [data-testid="stVerticalBlockBorderWrapper"] { border-color:var(--border); border-radius:14px; }
    [data-testid="stMetric"] {
        background:var(--surface); border:1px solid var(--border); border-radius:14px; padding:1rem;
    }
    [data-testid="stMetricLabel"] p, [data-testid="stMetricValue"] { color:var(--text); }
    .stButton button, .stDownloadButton button {
        border-radius:10px; border:1px solid var(--border); background:var(--surface-2);
        color:var(--text); font-weight:700; min-height:2.7rem;
    }
    .stButton button:hover, .stDownloadButton button:hover { border-color:var(--primary-2); color:var(--text); }
    .stButton button[kind="primary"] {
        border:0; color:#fff;
        background:linear-gradient(100deg, var(--primary), #3f8cf0);
    }
    .stButton button p, .stDownloadButton button p { color:inherit; }
    div[data-baseweb="input"], div[data-baseweb="base-input"], div[data-baseweb="textarea"],
    div[data-baseweb="select"] > div {
        background:var(--surface) !important; border-color:var(--border);
    }
    input, textarea { color:var(--text) !important; }
    [data-testid="stFileUploaderDropzone"] { background:var(--surface); border:1px dashed var(--primary); }
    [data-testid="stExpander"] details { background:var(--surface); border-color:var(--border); border-radius:12px; }
    #MainMenu, footer { visibility:hidden; }
    @media (max-width: 900px) {
        .block-container { padding:3rem 1rem; }
        .tp-title { font-size:1.45rem; }
    }
    </style>
    """,
    unsafe_allow_html=True,
)


# =============================================================================
# BACKEND AND MCP INTEGRATION (same requests and behaviour as before)
# =============================================================================
def api_request(method, endpoint, **kwargs):
    response = httpx.request(method, f"{API_URL}{endpoint}", timeout=kwargs.pop("timeout", 6.0), **kwargs)
    response.raise_for_status()
    return response.json()


def parse_mcp_result(result):
    parsed = []
    for item in getattr(result, "content", []):
        if hasattr(item, "text"):
            try:
                parsed.append(json.loads(item.text))
            except json.JSONDecodeError:
                parsed.append(item.text)
        else:
            parsed.append(str(item))
    if getattr(result, "isError", False):
        return {"status": "error", "message": parsed}
    return parsed[0] if len(parsed) == 1 else parsed


async def mcp_operation(operation, tool_name=None, arguments=None):
    async with streamable_http_client(MCP_URL) as (read_stream, write_stream):
        async with ClientSession(read_stream, write_stream) as session:
            await session.initialize()
            if operation == "list":
                result = await session.list_tools()
                return result.tools
            if operation == "call":
                result = await session.call_tool(tool_name, arguments or {})
                return parse_mcp_result(result)
            raise ValueError("Unsupported MCP operation.")


def run_mcp(operation, tool_name=None, arguments=None):
    return asyncio.run(mcp_operation(operation, tool_name, arguments))


@st.cache_data(ttl=10, show_spinner=False)
def load_documents():
    return api_request("GET", "/api/v1/documents/list").get("documents", [])


@st.cache_data(ttl=15, show_spinner=False)
def cached_health(endpoint):
    return api_request("GET", endpoint).get("status", "unknown")


def safe_health(endpoint, key="status"):
    try:
        if key == "status":
            return cached_health(endpoint)
        return api_request("GET", endpoint).get(key, "unknown")
    except httpx.HTTPError:
        return "unavailable"


# =============================================================================
# UI COMPONENTS
# =============================================================================
def page_header(page):
    icon, group, subtitle, _ = PAGE_META[page]
    st.markdown(
        f'<div class="tp-hero"><div class="tp-group">{group}</div>'
        f'<div class="tp-title">{icon} {page}</div>'
        f'<div class="tp-subtitle">{subtitle}</div></div>',
        unsafe_allow_html=True,
    )


def section_header(title, note=None):
    st.markdown(f"#### {title}")
    if note:
        st.caption(note)


def stat_card(label, value, tone=None):
    dot = f'<span class="tp-dot tp-{tone}"></span>' if tone else ""
    st.markdown(
        f'<div class="tp-stat"><div class="tp-stat-label">{escape(label)}</div>'
        f'<div class="tp-stat-value">{dot}{escape(str(value))}</div></div>',
        unsafe_allow_html=True,
    )


def badge(text):
    st.markdown(f'<span class="tp-badge">{escape(str(text))}</span>', unsafe_allow_html=True)


def health_tone(status):
    return {"healthy": "good", "unavailable": "bad"}.get(status, "warn")


def document_table(documents):
    st.dataframe(
        [
            {
                "Document": doc.get("filename", "Unknown"),
                "Document ID": doc.get("document_id", "N/A"),
                "Indexed chunks": doc.get("total_chunks", 0),
            }
            for doc in documents
        ],
        width="stretch",
        hide_index=True,
    )


def open_page(page):
    st.session_state["selected_page"] = page


# =============================================================================
# PAGES
# =============================================================================
def render_overview():
    backend_status = safe_health("/health")
    backend_version = "N/A"
    try:
        backend_version = api_request("GET", "/health").get("version", "N/A")
    except httpx.HTTPError:
        pass
    database_status = safe_health("/health/database")
    vector_status = safe_health("/health/vector")

    try:
        documents = load_documents()
        document_error = None
    except httpx.HTTPError as error:
        documents, document_error = [], str(error)

    total_chunks = sum(int(doc.get("total_chunks", 0) or 0) for doc in documents)

    cards = st.columns(5)
    with cards[0]:
        stat_card("API service", str(backend_status).title(), health_tone(backend_status))
    with cards[1]:
        stat_card("Database", str(database_status).title(), health_tone(database_status))
    with cards[2]:
        stat_card("Vector store", str(vector_status).title(), health_tone(vector_status))
    with cards[3]:
        stat_card("Documents", len(documents))
    with cards[4]:
        stat_card("Indexed chunks", total_chunks)

    st.caption(f"Backend version {backend_version}")
    if document_error:
        st.warning("Document inventory could not be loaded from the backend.")

    section_header("Workspaces", "Choose where you want to work.")
    columns = st.columns(3)
    for index, page in enumerate(PAGES[1:]):
        icon, _, _, description = PAGE_META[page]
        with columns[index % 3]:
            with st.container(border=True):
                st.markdown(f"**{icon} {page}**")
                st.caption(description)
                st.button("Open", key=f"open_{page}", on_click=open_page, args=(page,), width="stretch")

    section_header("Requirement library", "Documents registered with the backend (first 8).")
    if documents:
        document_table(documents[:8])
    else:
        st.info("Your document library is empty. Upload a requirement file to get started.")

    if st.button("Refresh workspace", icon=":material/refresh:"):
        load_documents.clear()
        cached_health.clear()
        st.rerun()


def render_test_generator():
    with st.container(border=True):
        requirements = st.text_area(
            "Application requirements",
            placeholder=(
                "Example: A registered user can sign in with valid credentials. Invalid credentials "
                "show an error. Empty fields show validation messages."
            ),
            height=190,
        )
        st.caption("Output includes test type, preconditions, execution steps and expected result.")
        generate = st.button("Generate test cases", type="primary", icon=":material/auto_awesome:")

    if generate:
        if len(requirements.strip()) < 10:
            st.warning("Please enter at least 10 characters of requirements.")
        else:
            with st.spinner("Analysing requirements and generating test coverage..."):
                try:
                    result = api_request("POST", "/api/v1/ai/test-cases", json={"prompt": requirements})
                    st.session_state["generated_test_cases"] = result.get("test_cases", [])
                    st.session_state["generated_test_cases_input"] = requirements
                except httpx.HTTPError as error:
                    st.error(f"Test-case generation failed: {error}")

    test_cases = st.session_state.get("generated_test_cases")
    if test_cases is None:
        return

    section_header("Generated test suite", f"{len(test_cases)} structured test cases returned.")
    if not test_cases:
        st.info("The model returned no test cases. Try refining the requirement.")
        return

    for index, case in enumerate(test_cases, 1):
        with st.expander(f"TC-{index:02d}  ·  {case.get('title', 'Test case')}", expanded=index == 1):
            badge(case.get("test_type", "Unspecified"))
            left, right = st.columns([1, 2])
            with left:
                st.markdown("**Preconditions**")
                for item in case.get("preconditions", []):
                    st.markdown(f"- {item}")
            with right:
                st.markdown("**Execution steps**")
                for step_no, step in enumerate(case.get("steps", []), 1):
                    st.write(f"{step_no}. {step}")
            st.markdown("**Expected result**")
            st.info(case.get("expected_result", "N/A"))

    st.download_button(
        "Download JSON test suite",
        data=json.dumps(test_cases, indent=2),
        file_name="testpilot_test_cases.json",
        mime="application/json",
        icon=":material/download:",
    )


def render_rag_assistant():
    try:
        documents = load_documents()
        options = {"All indexed documents": None}
        for doc in documents:
            name = doc.get("filename", "Unknown")
            doc_id = doc.get("document_id", "")
            options[f"{name} · {doc_id[:8]}"] = doc_id
    except httpx.HTTPError as error:
        options = {"All indexed documents": None}
        st.warning(f"Could not load document scope: {error}")

    with st.container(border=True):
        scope_col, depth_col = st.columns([3, 1])
        with scope_col:
            selected_scope = st.selectbox("Knowledge scope", list(options.keys()))
        with depth_col:
            top_k = st.selectbox("Retrieval depth", [3, 5, 7, 10], index=1)
        question = st.text_area(
            "Your question",
            placeholder="Ask about a workflow, business rule, validation or acceptance criterion...",
            height=125,
        )
        search = st.button("Search knowledge base", type="primary", icon=":material/search:")

    if search:
        if len(question.strip()) < 3:
            st.warning("Please enter a question with at least 3 characters.")
        else:
            with st.spinner("Retrieving relevant chunks and generating an answer..."):
                try:
                    result = api_request(
                        "POST",
                        "/api/v1/rag/ask",
                        json={
                            "question": question,
                            "top_k": top_k,
                            "document_id": options[selected_scope],
                        },
                    )
                    st.session_state["last_rag_result"] = result
                    st.session_state["last_rag_question"] = question
                except httpx.HTTPError as error:
                    st.error(f"RAG request failed: {error}")

    result = st.session_state.get("last_rag_result")
    if not result:
        return

    with st.chat_message("user"):
        st.write(st.session_state.get("last_rag_question", ""))
    with st.chat_message("assistant"):
        st.markdown(result.get("answer", "No answer returned."))

    citations = result.get("citations", [])
    section_header("Evidence and citations", f"{len(citations)} source references returned.")
    if not citations:
        st.info("No citations were returned for this answer.")
    for i, citation in enumerate(citations, 1):
        with st.expander(f"Source {i}  ·  {citation.get('source', 'Unknown source')}"):
            c1, c2, c3 = st.columns(3)
            c1.caption(f"Page: {citation.get('page') or 'N/A'}")
            c2.caption(f"Chunk: {citation.get('chunk_index', 'N/A')}")
            c3.caption(f"Document: {str(citation.get('document_id', 'N/A'))[:12]}")


def render_documents():
    upload_tab, inventory_tab = st.tabs(["Upload", "Inventory"])

    with upload_tab:
        uploaded_file = st.file_uploader(
            "Choose a requirement document (PDF, TXT or Markdown, up to 10 MB)",
            type=["pdf", "txt", "md"],
        )
        if uploaded_file:
            st.markdown(f"**{uploaded_file.name}**")
            st.caption(f"{uploaded_file.size / 1024:.1f} KB  ·  {uploaded_file.type or 'Unknown type'}")
            if uploaded_file.size > MAX_FILE_SIZE:
                st.error("The selected file exceeds the 10 MB limit.")
            elif uploaded_file.size == 0:
                st.error("The selected file is empty.")
            elif st.button("Upload and index document", type="primary", icon=":material/upload_file:"):
                with st.spinner("Uploading, parsing and indexing document..."):
                    try:
                        result = api_request(
                            "POST",
                            "/api/v1/documents/upload",
                            files={
                                "file": (
                                    uploaded_file.name,
                                    uploaded_file.getvalue(),
                                    uploaded_file.type or "application/octet-stream",
                                )
                            },
                            timeout=180.0,
                        )
                        load_documents.clear()
                        st.success("Document processed successfully.")
                        a, b, c = st.columns(3)
                        a.metric("Status", str(result.get("status", "success")).title())
                        b.metric("Indexed chunks", result.get("total_chunks", 0))
                        c.metric("Document ID", str(result.get("document_id", "N/A"))[:8])
                    except httpx.HTTPError as error:
                        st.error(f"Document upload failed: {error}")

    with inventory_tab:
        try:
            inventory = load_documents()
            if inventory:
                document_table(inventory)
            else:
                st.info("No documents have been uploaded yet.")
        except httpx.HTTPError:
            st.warning("Backend API is not reachable. Start FastAPI, then refresh the inventory.")
        if st.button("Refresh document inventory", icon=":material/refresh:"):
            load_documents.clear()
            st.rerun()


def render_playwright():
    with st.container(border=True):
        badge("Supported scenario")
        st.markdown("**sauce_demo_login**")
        st.caption(
            "The MCP server launches headless Chromium, performs the predefined login flow "
            "and checks the inventory page."
        )
        run = st.button("Run SauceDemo login test", type="primary", icon=":material/play_arrow:")

    if run:
        with st.spinner("Starting browser and executing workflow..."):
            try:
                result = run_mcp(
                    "call",
                    "execute_playwright_test",
                    {"test_case": json.dumps({"scenario": "sauce_demo_login"})},
                )
                st.session_state["last_execution"] = result
            except Exception as error:
                st.error(f"Playwright execution failed: {error}")

    result = st.session_state.get("last_execution")
    if not result:
        return

    status = result.get("status", "unknown")
    if status == "passed":
        st.success("The browser workflow passed.")
    elif status == "failed":
        st.error("The browser workflow failed. Open Failure Analysis for available evidence.")
    else:
        st.info(f"Execution status: {status}")
    a, b = st.columns(2)
    a.metric("Execution status", str(status).title())
    b.metric("Duration", f"{result.get('duration_seconds', 0)} sec")
    st.caption(f"Execution ID: {result.get('execution_id', 'N/A')}")
    with st.expander("Execution response", expanded=True):
        st.json(result)


def render_mcp_explorer():
    if st.button("Connect and load tools", type="primary", icon=":material/cable:"):
        with st.spinner("Connecting to TestPilot MCP..."):
            try:
                tools = run_mcp("list")
                st.session_state["mcp_tools"] = [
                    {"name": tool.name, "description": tool.description, "input_schema": tool.input_schema}
                    for tool in tools
                ]
                st.success(f"{len(tools)} tools discovered.")
            except Exception as error:
                st.error(f"MCP connection failed: {type(error).__name__}: {error}")

    tools = st.session_state.get("mcp_tools", [])
    if tools:
        selected_name = st.selectbox("Registered tool", [tool["name"] for tool in tools])
        selected_tool = next(tool for tool in tools if tool["name"] == selected_name)

        schema_col, invoke_col = st.columns(2)
        with schema_col:
            with st.container(border=True):
                st.markdown(f"**{selected_name}**")
                st.caption(selected_tool.get("description") or "No description provided.")
                st.markdown("**Input schema**")
                st.json(selected_tool["input_schema"])
        with invoke_col:
            arguments_text = st.text_area("Tool arguments (JSON)", value="{}", height=200)
            if st.button("Invoke selected tool", type="primary", icon=":material/play_arrow:"):
                try:
                    arguments = json.loads(arguments_text)
                    with st.spinner("Invoking MCP tool..."):
                        result = run_mcp("call", selected_name, arguments)
                    st.session_state["last_mcp_result"] = result
                    st.session_state["last_mcp_tool"] = selected_name
                except json.JSONDecodeError:
                    st.error("Arguments must be valid JSON.")
                except Exception as error:
                    st.error(f"Tool invocation failed: {error}")

    if "last_mcp_result" in st.session_state:
        section_header(f"Latest response · {st.session_state.get('last_mcp_tool', 'MCP tool')}")
        st.json(st.session_state["last_mcp_result"])


def render_failure_analysis():
    st.caption("This view uses the latest execution retained in the Streamlit session.")
    result = st.session_state.get("last_execution")
    if not result:
        st.info("No execution is available in this session. Run the SauceDemo workflow first.")
        st.button("Go to test execution", on_click=open_page, args=("Playwright Test Execution",))
        return

    status = result.get("status", "unknown")
    if status == "failed":
        st.error("Latest browser execution failed.")
    else:
        st.success(f"Latest browser execution status: {status.upper()}")
    a, b = st.columns(2)
    a.metric("Status", str(status).title())
    b.metric("Duration", f"{result.get('duration_seconds', 0)} sec")
    st.caption(f"Execution ID: {result.get('execution_id', 'N/A')}")

    with st.container(border=True):
        st.markdown("**Execution message**")
        st.write(result.get("message", "No execution message was returned."))

    if status == "failed":
        try:
            screenshot = run_mcp("call", "capture_screenshot", {"test_id": result["execution_id"]})
            screenshot_path = screenshot.get("screenshot_path") if isinstance(screenshot, dict) else None
            if screenshot_path and Path(screenshot_path).exists():
                st.image(screenshot_path, caption="Captured failure screenshot", width="stretch")
            else:
                st.info("No screenshot file is available for this execution.")
        except Exception as error:
            st.warning(f"Could not retrieve failure screenshot: {error}")

    with st.expander("Raw execution response"):
        st.json(result)


def render_bug_report():
    with st.container(border=True):
        title = st.text_input("Bug title", placeholder="Example: Login accepts an empty password")
        description = st.text_area(
            "Description", placeholder="Describe the observed behaviour and its impact...", height=100
        )
        steps_text = st.text_area(
            "Steps to reproduce",
            placeholder="1. Open the login page\n2. Enter a username\n3. Submit the form",
            height=125,
        )
        left, right = st.columns(2)
        with left:
            expected_result = st.text_area("Expected result", height=105)
        with right:
            actual_result = st.text_area("Actual result", height=105)
        severity = st.select_slider("Severity", options=["low", "medium", "high", "critical"], value="medium")
        submit = st.button("Generate bug report", type="primary", icon=":material/bug_report:")

    if submit:
        if not all(value.strip() for value in [title, description, steps_text, expected_result, actual_result]):
            st.warning("Complete all fields before generating the report.")
        else:
            try:
                result = run_mcp(
                    "call",
                    "generate_bug_report",
                    {
                        "title": title,
                        "description": description,
                        "steps": [line.strip() for line in steps_text.splitlines() if line.strip()],
                        "expected_result": expected_result,
                        "actual_result": actual_result,
                        "severity": severity,
                    },
                )
                st.session_state["last_bug_report"] = result
                st.success("Bug report draft generated.")
            except Exception as error:
                st.error(f"Bug report generation failed: {error}")

    bug_report = st.session_state.get("last_bug_report")
    if bug_report:
        section_header("Generated defect draft")
        with st.container(border=True):
            st.json(bug_report)
        st.download_button(
            "Download bug report JSON",
            data=json.dumps(bug_report, indent=2),
            file_name="testpilot_bug_report.json",
            mime="application/json",
            icon=":material/download:",
        )


# =============================================================================
# NAVIGATION
# =============================================================================
RENDERERS = {
    "Overview": render_overview,
    "AI Test Case Generator": render_test_generator,
    "RAG Knowledge Assistant": render_rag_assistant,
    "Document Management": render_documents,
    "Playwright Test Execution": render_playwright,
    "MCP Tool Explorer": render_mcp_explorer,
    "Failure Analysis": render_failure_analysis,
    "Bug Report Generator": render_bug_report,
}

with st.sidebar:
    st.markdown(
        '<div class="tp-brand"><div class="tp-logo">🧪</div>'
        "<div><b>TestPilot AI</b><span>Quality Engineering Studio</span></div></div>",
        unsafe_allow_html=True,
    )
    selected_page = st.radio(
        "Navigate",
        PAGES,
        key="selected_page",
        format_func=lambda page: f"{PAGE_META[page][0]}  {page}",
        label_visibility="collapsed",
    )
    st.divider()
    st.caption("FastAPI · RAG · MCP · Playwright")

page_header(selected_page)
RENDERERS[selected_page]()