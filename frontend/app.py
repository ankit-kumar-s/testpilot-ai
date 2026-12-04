
import httpx
import streamlit as st


# Central configuration for the dashboard and backend connection.
API_URL = "http://127.0.0.1:8000"
MAX_FILE_SIZE = 10 * 1024 * 1024

st.set_page_config(
    page_title="TestPilot AI",
    page_icon="🧪",
    layout="wide",
    initial_sidebar_state="expanded",
)


# Apply shared styling to maintain a consistent dashboard layout.
st.markdown(
    """
    <style>
        .block-container {
            padding-top: 1.8rem;
            padding-bottom: 2rem;
        }
        [data-testid="stSidebar"] {
            border-right: 1px solid rgba(128, 128, 128, 0.2);
        }
    </style>
    """,
    unsafe_allow_html=True,
)


# Define the dashboard modules available through sidebar navigation.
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


# Render the application branding and navigation menu.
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


# Display application health and available modules on the overview page.
if selected_page == "Overview":
    st.subheader("Quality Engineering Dashboard")
    st.write(
        "Your central workspace for AI-powered test generation, "
        "requirement analysis and browser automation."
    )

    # Retrieve backend health information for the dashboard overview.
    try:
        response = httpx.get(f"{API_URL}/health", timeout=5.0)
        response.raise_for_status()
        backend = response.json()

        backend_status = backend.get("status", "unknown")
        backend_version = backend.get("version", "unknown")

    except httpx.HTTPError:
        backend_status = "Unavailable"
        backend_version = "N/A"

    col1, col2, col3 = st.columns(3)

    col1.metric("Backend Status", backend_status)
    col2.metric("Application Version", backend_version)
    col3.metric("Available Modules", len(PAGES))

    st.divider()
    st.subheader("Platform Modules")

    columns = st.columns(4)

    for index, page in enumerate(PAGES[1:]):
        with columns[index % 4]:
            st.container(border=True).write(f"**{page}**")


# Generate structured test cases from application requirements.
elif selected_page == "AI Test Case Generator":
    st.subheader("Generate Test Cases")
    st.write(
        "Convert application requirements into structured "
        "positive, negative, boundary and edge test cases."
    )

    requirements = st.text_area(
        "Application Requirements",
        placeholder=(
            "Example: Users should be able to log in using "
            "a valid username and password. Invalid credentials "
            "should display an error message."
        ),
        height=180,
    )

    # Submit requirements to the existing AI test-case generation API.
    if st.button("Generate Test Cases", type="primary"):
        if len(requirements.strip()) < 10:
            st.warning(
                "Please enter at least 10 characters of requirements."
            )

        else:
            with st.spinner("Generating test cases..."):
                try:
                    response = httpx.post(
                        f"{API_URL}/api/v1/ai/test-cases",
                        json={"prompt": requirements},
                        timeout=120.0,
                    )
                    response.raise_for_status()
                    result = response.json()

                    test_cases = result.get("test_cases", [])

                    if not test_cases:
                        st.warning("No test cases were generated.")

                    else:
                        st.success(
                            f"Successfully generated {len(test_cases)} test cases."
                        )

                        for index, test_case in enumerate(
                            test_cases, start=1
                        ):
                            with st.expander(
                                f"{index}. "
                                f"{test_case.get('title', 'Test Case')}"
                            ):
                                st.markdown(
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

                except httpx.HTTPStatusError as error:
                    st.error(
                        f"Test-case generation failed: "
                        f"{error.response.text}"
                    )

                except httpx.HTTPError as error:
                    st.error(
                        f"Unable to connect to backend: {error}"
                    )

                except (ValueError, KeyError) as error:
                    st.error(
                        f"Invalid response received: {error}"
                    )

                except Exception as error:
                    st.error(f"Unexpected error: {error}")


# Upload and ingest requirement documents into PostgreSQL and pgvector.
elif selected_page == "Document Management":
    st.subheader("Upload Requirement Documents")
    st.write(
        "Upload application requirements to extract content, "
        "generate embeddings and store document chunks in pgvector."
    )

    uploaded_file = st.file_uploader(
        "Choose a requirement document",
        type=["pdf", "txt", "md"],
        help=(
            "Supported formats: PDF, TXT and Markdown. "
            "Maximum size: 10 MB."
        ),
    )

    if uploaded_file:
        st.info(
            f"Selected file: {uploaded_file.name} "
            f"({uploaded_file.size / 1024:.2f} KB)"
        )

        # Submit the document to the existing ingestion API.
        if st.button(
            "Upload and Process Document",
            type="primary",
        ):
            if uploaded_file.size > MAX_FILE_SIZE:
                st.error("File size exceeds the 10 MB limit.")

            elif uploaded_file.size == 0:
                st.error("The selected file is empty.")

            else:
                with st.spinner(
                    "Extracting content, generating embeddings "
                    "and storing document chunks..."
                ):
                    try:
                        response = httpx.post(
                            f"{API_URL}/api/v1/documents/upload",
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

                        response.raise_for_status()
                        result = response.json()

                        st.success(
                            "Document processed successfully!"
                        )

                        col1, col2, col3 = st.columns(3)

                        col1.metric(
                            "Processing Status",
                            result.get("status", "Success"),
                        )

                        col2.metric(
                            "Total Chunks",
                            result.get("total_chunks", 0),
                        )

                        document_id = result.get(
                            "document_id", "N/A"
                        )

                        col3.metric(
                            "Document ID",
                            document_id[:8],
                        )

                        st.divider()
                        st.markdown("**Document Details**")

                        st.write(
                            f"Filename: "
                            f"{result.get('filename', uploaded_file.name)}"
                        )

                        st.write(
                            f"Document ID: {document_id}"
                        )

                    except httpx.HTTPStatusError as error:
                        st.error(
                            f"Document processing failed: "
                            f"{error.response.text}"
                        )

                    except httpx.HTTPError as error:
                        st.error(
                            f"Unable to connect to backend: {error}"
                        )

                    except (ValueError, KeyError) as error:
                        st.error(
                            f"Invalid response received: {error}"
                        )

                    except Exception as error:
                        st.error(
                            f"Unexpected error: {error}"
                        )


# Display an integration placeholder until the remaining modules are implemented.
else:
    st.info(
        f"{selected_page} is being integrated. "
        "The dashboard foundation is ready."
    )
