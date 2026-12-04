import asyncio
import json
from pathlib import Path

import httpx
import streamlit as st
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client


# Application configuration.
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

PAGE_META = {
    "Overview": ("⌂", "Your quality engineering command centre", "OVERVIEW"),
    "AI Test Case Generator": ("✳", "Turn requirements into structured test coverage", "AI WORKSPACE"),
    "RAG Knowledge Assistant": ("⌕", "Explore your indexed requirements with grounded answers", "KNOWLEDGE"),
    "Document Management": ("▤", "Manage the source documents behind your QA knowledge base", "KNOWLEDGE"),
    "Playwright Test Execution": ("▷", "Run the approved browser workflow and inspect its outcome", "AUTOMATION"),
    "MCP Tool Explorer": ("⌘", "Inspect and invoke the tools exposed by your MCP server", "INTEGRATIONS"),
    "Failure Analysis": ("⌁", "Review the latest execution and available failure evidence", "AUTOMATION"),
    "Bug Report Generator": ("＋", "Turn observed behaviour into a structured defect draft", "QUALITY"),
}

st.set_page_config(
    page_title="TestPilot AI | Quality Engineering",
    page_icon="🧪",
    layout="wide",
    initial_sidebar_state="expanded",
)


# Original visual identity: deep ink canvas, layered graphite surfaces and a warm lime signal accent.
st.markdown(
    """
    <style>
    :root {
        --ink: #0b0e13;
        --panel: #121821;
        --panel-2: #171f2a;
        --panel-3: #1d2834;
        --line: #2a3744;
        --line-soft: rgba(151, 174, 188, .13);
        --text: #edf3f1;
        --muted: #94a5a7;
        --accent: #c7f36b;
        --accent-ink: #17200b;
        --blue: #83b8d4;
        --danger: #ff8c85;
        --success: #aee6a0;
        --warning: #f4cb77;
    }

    html, body, [class*="css"] { font-family: 'Segoe UI', Arial, sans-serif; }
    .stApp { background: var(--ink); color: var(--text); }
    [data-testid="stHeader"] { background: rgba(11,14,19,.94); }
    [data-testid="stToolbar"] { right: 1rem; }
    .block-container { max-width: 1480px; padding: 2.1rem 3rem 4rem; }
    [data-testid="stSidebar"] {
        background: #0e141c;
        border-right: 1px solid var(--line);
    }
    [data-testid="stSidebar"] > div:first-child { padding-top: 1.6rem; }
    [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p { color: var(--muted); }
    [data-testid="stSidebar"] hr { border-color: var(--line); margin: 1.1rem 0; }

    h1, h2, h3, h4 { color: var(--text) !important; letter-spacing: -.045em; }
    h1 { font-size: 2.35rem !important; font-weight: 800 !important; }
    h2 { font-size: 1.55rem !important; font-weight: 750 !important; }
    h3 { font-size: 1.12rem !important; font-weight: 750 !important; }
    p, li, label { color: #c4d0ce; }
    .tp-brand { display:flex; align-items:center; gap:12px; padding: .45rem 0 1.1rem; }
    .tp-mark {
        width:42px; height:42px; display:flex; align-items:center; justify-content:center;
        border-radius:13px; background:var(--accent); color:var(--accent-ink);
        font-size:22px; font-weight:900; box-shadow:0 0 28px rgba(199,243,107,.12);
    }
    .tp-brand-name { color:var(--text); font-size:1.18rem; font-weight:800; letter-spacing:-.04em; }
    .tp-brand-sub { color:var(--muted); font-size:.72rem; margin-top:2px; }
    .tp-eyebrow {
        color:var(--accent); font:500 .68rem Consolas, monospace;
        letter-spacing:.16em; text-transform:uppercase; margin-bottom:.55rem;
    }
    .tp-page-subtitle { color:var(--muted); font-size:.96rem; margin-top:-.65rem; margin-bottom:1.7rem; }
    .tp-rule { height:1px; background:var(--line); margin:1.45rem 0 1.7rem; }
    .tp-card {
        background:linear-gradient(145deg, var(--panel-2), var(--panel));
        border:1px solid var(--line); border-radius:16px; padding:18px 19px;
        min-height:116px;
    }
    .tp-card-label { color:var(--muted); font-size:.76rem; font-weight:650; }
    .tp-card-value { color:var(--text); font-size:1.65rem; font-weight:800; letter-spacing:-.05em; margin-top:9px; }
    .tp-card-note { color:var(--muted); font-size:.72rem; margin-top:4px; }
    .tp-module {
        background:var(--panel); border:1px solid var(--line); border-radius:15px;
        padding:18px; min-height:142px; transition:border .18s ease, transform .18s ease;
    }
    .tp-module:hover { border-color:rgba(199,243,107,.55); transform:translateY(-2px); }
    .tp-module-icon {
        width:34px; height:34px; display:flex; align-items:center; justify-content:center;
        border-radius:10px; background:rgba(199,243,107,.1); color:var(--accent);
        font-size:1.1rem; margin-bottom:13px;
    }
    .tp-module-title { color:var(--text); font-size:.9rem; font-weight:800; margin-bottom:7px; }
    .tp-module-copy { color:var(--muted); font-size:.76rem; line-height:1.55; }
    .tp-section-kicker { color:var(--muted); font:500 .68rem 'DM Mono',monospace; letter-spacing:.13em; text-transform:uppercase; }
    .tp-inline-note { color:var(--muted); font-size:.78rem; }
    .tp-pill {
        display:inline-block; border:1px solid var(--line); border-radius:100px;
        padding:4px 9px; color:var(--muted); font:500 .65rem Consolas,monospace;
        letter-spacing:.06em; text-transform:uppercase;
    }
    .tp-callout {
        background:rgba(199,243,107,.055); border:1px solid rgba(199,243,107,.2);
        border-radius:13px; padding:13px 15px; color:#dce8c7; font-size:.82rem;
    }

    [data-testid="stMetric"] {
        background:var(--panel); border:1px solid var(--line);
        border-radius:15px; padding:17px 18px;
    }
    [data-testid="stMetricLabel"] { color:var(--muted) !important; font-size:.75rem; }
    [data-testid="stMetricValue"] { color:var(--text) !important; font-weight:800; }
    [data-testid="stMetricDelta"] { font-size:.7rem; }
    [data-testid="stVerticalBlockBorderWrapper"] {
        background:var(--panel); border-color:var(--line); border-radius:15px;
    }
    .stButton > button, .stDownloadButton > button {
        border-radius:10px; min-height:2.65rem; padding:.45rem 1rem;
        border:1px solid var(--line); background:var(--panel-2);
        color:var(--text); font-weight:750; transition:all .18s ease;
    }
    .stButton > button:hover, .stDownloadButton > button:hover {
        border-color:var(--accent); color:var(--accent); background:var(--panel-3);
    }
    .stButton > button[kind="primary"],
    .stButton > button[kind="primary"] *,
    .stDownloadButton > button[kind="primary"] {
        background:var(--accent); color:var(--accent-ink) !important;
        border-color:var(--accent); font-weight:850;
    }
    .stButton > button[kind="primary"]:hover,
    .stButton > button[kind="primary"]:hover * {
        background:#d7ff85; border-color:#d7ff85; color:var(--accent-ink) !important;
    }
    .stButton > button:disabled,
    .stButton > button:disabled * {
        opacity:.58; color:#aab5ae !important; cursor:not-allowed;
    }
    .stButton > button[kind="primary"]:not(:disabled) {
        color:#17200b !important;
    }
    div[data-baseweb="input"], div[data-baseweb="textarea"], div[data-baseweb="select"] {
        background:var(--panel-2); border-color:var(--line); border-radius:10px;
    }
    input, textarea { color:var(--text) !important; }
    [data-testid="stFileUploader"] {
        background:var(--panel); border:1px dashed #50606b; border-radius:14px; padding:12px;
    }
    [data-testid="stDataFrame"], [data-testid="stTable"] {
        border:1px solid var(--line); border-radius:12px; overflow:hidden;
    }
    [data-testid="stExpander"] { border:1px solid var(--line); border-radius:12px; background:var(--panel); }
    [data-testid="stAlert"] { border-radius:12px; }
    [data-testid="stTabs"] button { color:var(--muted); font-weight:700; }
    [data-testid="stTabs"] button[aria-selected="true"] { color:var(--accent); }
    hr { border-color:var(--line); }
    code, pre { font-family:Consolas,monospace !important; }
    #MainMenu, footer { visibility:hidden; }
    @media(max-width:900px) {
        .block-container { padding:1.2rem 1rem 3rem; }
        h1 { font-size:1.8rem !important; }
    }
    </style>
    """,
    unsafe_allow_html=True,
)


# Shared helpers keep backend and MCP communication consistent.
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


def page_header(page):
    icon, subtitle, group = PAGE_META[page]
    st.markdown(f'<div class="tp-eyebrow">{group} / TESTPILOT AI</div>', unsafe_allow_html=True)
    st.title(f"{icon}  {page}")
    st.markdown(f'<div class="tp-page-subtitle">{subtitle}</div>', unsafe_allow_html=True)


def section_header(title, note=None):
    st.markdown(f"### {title}")
    if note:
        st.caption(note)


def module_card(icon, title, description):
    st.markdown(
        f"""
        <div class="tp-module">
            <div class="tp-module-icon">{icon}</div>
            <div class="tp-module-title">{title}</div>
            <div class="tp-module-copy">{description}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def safe_health(endpoint, key="status"):
    try:
        if key == "status":
            return cached_health(endpoint)
        return api_request("GET", endpoint).get(key, "unknown")
    except httpx.HTTPError:
        return "unavailable"


# Navigation and identity.
with st.sidebar:
    st.markdown(
        """
        <div class="tp-brand">
            <div class="tp-mark">✳</div>
            <div>
                <div class="tp-brand-name">TestPilot AI</div>
                <div class="tp-brand-sub">QUALITY ENGINEERING STUDIO</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.markdown('<div class="tp-eyebrow">WORKSPACE</div>', unsafe_allow_html=True)
    selected_page = st.radio("Navigate", PAGES, label_visibility="collapsed")
    st.markdown("---")
    st.markdown('<span class="tp-pill">MVP BUILD</span>', unsafe_allow_html=True)
    st.caption("AI-assisted quality engineering")
    st.caption("FastAPI · RAG · MCP · Playwright")


page_header(selected_page)


# OVERVIEW
if selected_page == "Overview":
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
    st.markdown('<div class="tp-section-kicker">Live system pulse</div>', unsafe_allow_html=True)
    metrics = st.columns(4)
    metrics[0].metric("API SERVICE", str(backend_status).upper())
    metrics[1].metric("DATABASE", str(database_status).upper())
    metrics[2].metric("SOURCE DOCUMENTS", len(documents))
    metrics[3].metric("INDEXED CHUNKS", total_chunks)
    st.caption(f"Build {backend_version}  ·  Vector store {str(vector_status).upper()}")
    if document_error:
        st.warning("Document inventory could not be loaded from the backend.")

    st.markdown('<div class="tp-rule"></div>', unsafe_allow_html=True)
    section_header("Your workbench", "Choose a workspace to continue.")
    descriptions = {
        "AI Test Case Generator": ("✳", "Create structured positive, negative and edge test cases from requirements."),
        "RAG Knowledge Assistant": ("⌕", "Ask questions grounded in the requirement documents you have indexed."),
        "Document Management": ("▤", "Upload and manage the source files used by the knowledge assistant."),
        "Playwright Test Execution": ("▷", "Run the supported SauceDemo browser workflow through MCP."),
        "MCP Tool Explorer": ("⌘", "Inspect the seven registered tools and invoke them with JSON arguments."),
        "Failure Analysis": ("⌁", "Review the latest browser run and inspect failure evidence when available."),
        "Bug Report Generator": ("＋", "Create a structured defect draft with reproduction steps and severity."),
    }
    cards = st.columns(3)
    for index, page in enumerate(PAGES[1:]):
        icon, description = descriptions[page]
        with cards[index % 3]:
            module_card(icon, page, description)

    st.markdown('<div class="tp-rule"></div>', unsafe_allow_html=True)
    section_header("Requirement library", "Latest documents registered with the backend.")
    if documents:
        st.dataframe(
            [
                {
                    "DOCUMENT": doc.get("filename", "Unknown"),
                    "DOCUMENT ID": doc.get("document_id", "N/A"),
                    "CHUNKS": doc.get("total_chunks", 0),
                }
                for doc in documents[:8]
            ],
            use_container_width=True,
            hide_index=True,
        )
    else:
        st.info("Your document library is empty. Upload a requirement file to get started.")
    if st.button("↻  Refresh workspace"):
        load_documents.clear()
        cached_health.clear()
        st.rerun()


# AI TEST CASE GENERATOR
elif selected_page == "AI Test Case Generator":
    section_header("Requirement input", "Describe the behaviour you want to validate. The model returns structured test cases.")
    requirements = st.text_area(
        "APPLICATION REQUIREMENTS",
        placeholder="Example: A registered user can sign in with valid credentials. Invalid credentials show an error. Empty fields show validation messages.",
        height=190,
        label_visibility="visible",
    )
    left, right = st.columns([1, 3])
    with left:
        generate = st.button("✳  Generate test cases", type="primary", use_container_width=True)
    with right:
        st.markdown('<div class="tp-inline-note">Output includes test type, preconditions, execution steps and expected result.</div>', unsafe_allow_html=True)

    if generate:
        if len(requirements.strip()) < 10:
            st.warning("Please enter at least 10 characters of requirements.")
        else:
            with st.spinner("Analysing requirements and generating test coverage..."):
                try:
                    result = api_request("POST", "/api/v1/ai/test-cases", json={"prompt": requirements})
                    test_cases = result.get("test_cases", [])
                    st.session_state["generated_test_cases"] = test_cases
                    st.session_state["generated_test_cases_input"] = requirements
                except httpx.HTTPError as error:
                    st.error(f"Test-case generation failed: {error}")

    test_cases = st.session_state.get("generated_test_cases")
    if test_cases is not None:
        st.markdown('<div class="tp-rule"></div>', unsafe_allow_html=True)
        section_header("Generated test suite", f"{len(test_cases)} structured test cases returned.")
        if test_cases:
            for index, case in enumerate(test_cases, 1):
                with st.expander(f"{index:02d}  ·  {case.get('title', 'Test case')}", expanded=index == 1):
                    st.markdown(f'<span class="tp-pill">{case.get("test_type", "UNSPECIFIED")}</span>', unsafe_allow_html=True)
                    st.markdown("**Preconditions**")
                    for item in case.get("preconditions", []):
                        st.write(f"• {item}")
                    st.markdown("**Execution steps**")
                    for step_no, step in enumerate(case.get("steps", []), 1):
                        st.write(f"{step_no}. {step}")
                    st.markdown("**Expected result**")
                    st.write(case.get("expected_result", "N/A"))
            st.download_button(
                "↓  Download JSON test suite",
                data=json.dumps(test_cases, indent=2),
                file_name="testpilot_test_cases.json",
                mime="application/json",
            )
        else:
            st.info("The model returned no test cases. Try refining the requirement.")


# RAG KNOWLEDGE ASSISTANT
elif selected_page == "RAG Knowledge Assistant":
    section_header("Ask your knowledge base", "Select the scope, ask a question and review the supporting source references.")
    try:
        documents = load_documents()
        options = {"All indexed documents": None}
        for doc in documents:
            name = doc.get("filename", "Unknown")
            doc_id = doc.get("document_id", "")
            options[f"{name} · {doc_id[:8]}"] = doc_id
    except httpx.HTTPError as error:
        documents, options = [], {"All indexed documents": None}
        st.warning(f"Could not load document scope: {error}")

    scope_col, topk_col = st.columns([3, 1])
    with scope_col:
        selected_scope = st.selectbox("KNOWLEDGE SCOPE", list(options.keys()))
    with topk_col:
        top_k = st.selectbox("RETRIEVAL DEPTH", [3, 5, 7, 10], index=1)
    question = st.text_area(
        "YOUR QUESTION",
        placeholder="Ask about a workflow, business rule, validation or acceptance criterion...",
        height=125,
    )
    if st.button("⌕  Search knowledge base", type="primary"):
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
    if result:
        st.markdown('<div class="tp-rule"></div>', unsafe_allow_html=True)
        section_header("Answer", "Generated from retrieved document context.")
        with st.container(border=True):
            st.markdown(result.get("answer", "No answer returned."))
        citations = result.get("citations", [])
        section_header("Evidence and citations", f"{len(citations)} source references returned.")
        if citations:
            for i, citation in enumerate(citations, 1):
                with st.expander(f"Source {i}  ·  {citation.get('source', 'Unknown source')}"):
                    c1, c2, c3 = st.columns(3)
                    c1.caption(f"PAGE\n{citation.get('page') or 'N/A'}")
                    c2.caption(f"CHUNK\n{citation.get('chunk_index', 'N/A')}")
                    c3.caption(f"DOCUMENT\n{str(citation.get('document_id', 'N/A'))[:12]}")
        else:
            st.info("No citations were returned for this answer.")


# DOCUMENT MANAGEMENT
elif selected_page == "Document Management":
    section_header("Add to your knowledge base", "Supported formats: PDF, TXT and Markdown. Maximum file size: 10 MB.")
    uploaded_file = st.file_uploader("Choose a requirement document", type=["pdf", "txt", "md"])
    if uploaded_file:
        f1, f2 = st.columns([3, 1])
        f1.markdown(f"**{uploaded_file.name}**")
        f1.caption(f"{uploaded_file.size / 1024:.1f} KB  ·  {uploaded_file.type or 'Unknown type'}")
        if uploaded_file.size > MAX_FILE_SIZE:
            st.error("The selected file exceeds the 10 MB limit.")
        elif uploaded_file.size == 0:
            st.error("The selected file is empty.")
        elif st.button("＋  Upload and index document", type="primary"):
            with st.spinner("Uploading, parsing and indexing document..."):
                try:
                    result = api_request(
                        "POST",
                        "/api/v1/documents/upload",
                        files={"file": (uploaded_file.name, uploaded_file.getvalue(), uploaded_file.type or "application/octet-stream")},
                        timeout=180.0,
                    )
                    load_documents.clear()
                    st.success("Document processed successfully.")
                    a, b, c = st.columns(3)
                    a.metric("STATUS", str(result.get("status", "success")).upper())
                    b.metric("INDEXED CHUNKS", result.get("total_chunks", 0))
                    c.metric("DOCUMENT ID", str(result.get("document_id", "N/A"))[:8])
                except httpx.HTTPError as error:
                    st.error(f"Document upload failed: {error}")

    st.markdown('<div class="tp-rule"></div>', unsafe_allow_html=True)
    section_header("Document inventory", "Files currently registered by the backend.")
    try:
        inventory = load_documents()
        if inventory:
            st.dataframe(
                [
                    {
                        "DOCUMENT": doc.get("filename", "N/A"),
                        "DOCUMENT ID": doc.get("document_id", "N/A"),
                        "INDEXED CHUNKS": doc.get("total_chunks", 0),
                    }
                    for doc in inventory
                ],
                use_container_width=True,
                hide_index=True,
            )
        else:
            st.info("No documents have been uploaded yet.")
    except httpx.HTTPError:
        st.warning("Backend API is not reachable. Start FastAPI, then refresh the inventory.")
    if st.button("↻  Refresh document inventory"):
        load_documents.clear()
        st.rerun()


# PLAYWRIGHT EXECUTION
elif selected_page == "Playwright Test Execution":
    section_header("Browser workflow", "Execute the currently implemented SauceDemo login scenario.")
    st.markdown(
        '<div class="tp-callout">SUPPORTED SCENARIO  ·  <b>sauce_demo_login</b><br/>'
        'The MCP server launches headless Chromium, performs the predefined login flow and checks the inventory page.</div>',
        unsafe_allow_html=True,
    )
    st.write("")
    if st.button("▷  Run SauceDemo login test", type="primary"):
        with st.spinner("Starting browser and executing workflow..."):
            try:
                result = run_mcp("call", "execute_playwright_test", {"test_case": json.dumps({"scenario": "sauce_demo_login"})})
                st.session_state["last_execution"] = result
            except Exception as error:
                st.error(f"Playwright execution failed: {error}")

    result = st.session_state.get("last_execution")
    if result:
        st.markdown('<div class="tp-rule"></div>', unsafe_allow_html=True)
        status = result.get("status", "unknown")
        if status == "passed":
            st.success("The browser workflow passed.")
        elif status == "failed":
            st.error("The browser workflow failed. Open Failure Analysis for available evidence.")
        else:
            st.info(f"Execution status: {status}")
        a, b = st.columns(2)
        a.metric("EXECUTION STATUS", str(status).upper())
        b.metric("DURATION", f"{result.get('duration_seconds', 0)} sec")
        st.caption(f"Execution ID: {result.get('execution_id', 'N/A')}")
        st.markdown("**Execution response**")
        st.json(result)


# MCP TOOL EXPLORER
elif selected_page == "MCP Tool Explorer":
    section_header("MCP connection", "Discover registered tools and invoke them using their declared input schema.")
    if st.button("↻  Connect and load tools", type="primary"):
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
        names = [tool["name"] for tool in tools]
        selected_name = st.selectbox("REGISTERED TOOL", names)
        selected_tool = next(tool for tool in tools if tool["name"] == selected_name)
        with st.container(border=True):
            st.markdown(f"**{selected_name}**")
            st.caption(selected_tool.get("description") or "No description provided.")
            st.markdown("**Input schema**")
            st.json(selected_tool["input_schema"])
        arguments_text = st.text_area("TOOL ARGUMENTS · JSON", value="{}", height=150)
        if st.button("▷  Invoke selected tool", type="primary"):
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
        st.markdown('<div class="tp-rule"></div>', unsafe_allow_html=True)
        section_header(f"Latest response · {st.session_state.get('last_mcp_tool', 'MCP tool')}")
        st.json(st.session_state["last_mcp_result"])


# FAILURE ANALYSIS
elif selected_page == "Failure Analysis":
    section_header("Latest execution evidence", "This view uses the latest execution retained in the Streamlit session.")
    result = st.session_state.get("last_execution")
    if not result:
        st.info("No execution is available in this session. Run the SauceDemo workflow first.")
    else:
        status = result.get("status", "unknown")
        if status == "failed":
            st.error("Latest browser execution failed.")
        else:
            st.success(f"Latest browser execution status: {status.upper()}")
        a, b = st.columns(2)
        a.metric("STATUS", str(status).upper())
        b.metric("DURATION", f"{result.get('duration_seconds', 0)} sec")
        st.caption(f"Execution ID: {result.get('execution_id', 'N/A')}")
        st.write(result.get("message", "No execution message was returned."))
        if status == "failed":
            try:
                screenshot = run_mcp("call", "capture_screenshot", {"test_id": result["execution_id"]})
                screenshot_path = screenshot.get("screenshot_path") if isinstance(screenshot, dict) else None
                if screenshot_path and Path(screenshot_path).exists():
                    st.image(screenshot_path, caption="Captured failure screenshot", use_container_width=True)
                else:
                    st.info("No screenshot file is available for this execution.")
            except Exception as error:
                st.warning(f"Could not retrieve failure screenshot: {error}")
        with st.expander("Raw execution response"):
            st.json(result)


# BUG REPORT GENERATOR
elif selected_page == "Bug Report Generator":
    section_header("Defect details", "Capture the observed behaviour and generate a structured bug report draft.")
    title = st.text_input("BUG TITLE", placeholder="Example: Login accepts an empty password")
    description = st.text_area("DESCRIPTION", placeholder="Describe the observed behaviour and its impact...", height=100)
    steps_text = st.text_area("STEPS TO REPRODUCE", placeholder="1. Open the login page\n2. Enter a username\n3. Submit the form", height=125)
    left, right = st.columns(2)
    with left:
        expected_result = st.text_area("EXPECTED RESULT", height=105)
    with right:
        actual_result = st.text_area("ACTUAL RESULT", height=105)
    severity = st.select_slider("SEVERITY", options=["low", "medium", "high", "critical"], value="medium")
    if st.button("＋  Generate bug report", type="primary"):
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
        st.markdown('<div class="tp-rule"></div>', unsafe_allow_html=True)
        section_header("Generated defect draft")
        with st.container(border=True):
            st.json(bug_report)
        st.download_button(
            "↓  Download bug report JSON",
            data=json.dumps(bug_report, indent=2),
            file_name="testpilot_bug_report.json",
            mime="application/json",
        )
