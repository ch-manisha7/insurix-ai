
import json
import html
import sqlite3
from pathlib import Path

import requests
import streamlit as st


# ============================================================
# CONFIGURATION
# ============================================================

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "data" / "insureflow.db"
API_URL = "http://127.0.0.1:8000/api"

st.set_page_config(
    page_title="Insurix AI | Insurance Copilot",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded",
)


# ============================================================
# SESSION STATE - NAVIGATION
# ============================================================

if "selected_page" not in st.session_state:
    st.session_state["selected_page"] = "Dashboard"

if "active_project" not in st.session_state:
    st.session_state["active_project"] = None

# Apply requested navigation BEFORE creating the radio widget.
if "pending_page" in st.session_state:
    st.session_state["selected_page"] = st.session_state.pop(
        "pending_page"
    )


# ============================================================
# PROFESSIONAL STYLING
# ============================================================

st.markdown("""
<style>
    .stApp {
        background-color: #F5F7FA;
        color: #1E293B;
    }

    .block-container {
        max-width: 1250px;
        padding-top: 2rem;
        padding-bottom: 3rem;
    }

    h1, h2, h3, h4 {
        color: #17365D !important;
        font-weight: 700 !important;
    }

    h1 { font-size: 30px !important; }
    h2 { font-size: 24px !important; }
    h3 { font-size: 19px !important; }

    p, li, label,
    [data-testid="stMarkdownContainer"] p,
    [data-testid="stCaptionContainer"] {
        color: #263548 !important;
        line-height: 1.65;
    }

    section[data-testid="stSidebar"] {
        background-color: #17365D;
    }

    section[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p,
    section[data-testid="stSidebar"] label,
    section[data-testid="stSidebar"] span,
    section[data-testid="stSidebar"] small {
        color: #FFFFFF !important;
    }

    section[data-testid="stSidebar"] [data-testid="stCaptionContainer"] {
        color: #DCE6F2 !important;
    }

    section[data-testid="stSidebar"] [role="radiogroup"] label:hover {
        background-color: #294B72;
        border-radius: 6px;
    }

    div[data-testid="stVerticalBlockBorderWrapper"] {
        background-color: #FFFFFF;
        border: 1px solid #D8E0EA;
        border-radius: 9px;
        padding: 14px;
    }

    div[data-testid="stMetric"] {
        background-color: #FFFFFF;
        border: 1px solid #D8E0EA;
        border-radius: 9px;
        padding: 16px;
    }

    div[data-testid="stMetricLabel"] {
        color: #475569 !important;
    }

    div[data-testid="stMetricValue"] {
        color: #17365D !important;
        font-weight: 750;
    }

    div.stButton > button,
    div.stFormSubmitButton > button {
        background-color: #24558A !important;
        color: #FFFFFF !important;
        border: 1px solid #24558A !important;
        border-radius: 7px !important;
        min-height: 42px;
        font-weight: 650;
        padding: 8px 18px;
    }

    div.stButton > button:hover,
    div.stFormSubmitButton > button:hover {
        background-color: #17365D !important;
        border-color: #17365D !important;
        color: #FFFFFF !important;
    }

    div.stButton > button:disabled,
    div.stFormSubmitButton > button:disabled {
        background-color: #CBD5E1 !important;
        color: #334155 !important;
        border-color: #CBD5E1 !important;
    }

    input, textarea {
        background-color: #FFFFFF !important;
        color: #172B4D !important;
        border: 1px solid #AAB8C8 !important;
    }

    input::placeholder, textarea::placeholder {
        color: #64748B !important;
        opacity: 1 !important;
    }

    [data-baseweb="select"] > div {
        background-color: #FFFFFF !important;
        color: #172B4D !important;
        border-color: #AAB8C8 !important;
    }

    [data-baseweb="popover"],
    [data-baseweb="menu"],
    [role="listbox"] {
        background-color: #FFFFFF !important;
    }

    [role="option"] {
        color: #172B4D !important;
    }

    [data-testid="stRadio"] label,
    [data-testid="stCheckbox"] label {
        color: #263548 !important;
    }

    [data-testid="stFileUploader"] {
        background-color: #FFFFFF;
        border: 1px dashed #8CA3BC;
        border-radius: 8px;
        padding: 12px;
    }

    [data-testid="stFileUploader"] * {
        color: #263548 !important;
    }

    [data-testid="stFileUploader"] button {
        background-color: #24558A !important;
        color: #FFFFFF !important;
    }

    .brand {
        color: #17365D;
        font-size: 30px;
        font-weight: 800;
    }

    .tagline {
        color: #52657C;
        font-size: 14px;
    }

    .evidence {
        background: #EDF4FB;
        border-left: 4px solid #3974AD;
        border-radius: 5px;
        padding: 13px 16px;
        margin: 10px 0;
        color: #1E3A56;
        line-height: 1.7;
        overflow-wrap: anywhere;
    }

    hr {
        border-color: #D8E0EA;
    }

    #MainMenu, footer {
        visibility: hidden;
    }
</style>
""", unsafe_allow_html=True)


# ============================================================
# GENERAL HELPERS
# ============================================================

def safe_json(value, default=None):
    if default is None:
        default = {}

    if isinstance(value, (dict, list)):
        return value

    if not value:
        return default

    try:
        return json.loads(value)
    except (ValueError, TypeError):
        return default


def readable(value):
    if value is None or value == "":
        return "Not provided"

    if isinstance(value, bool):
        return "Yes" if value else "No"

    if isinstance(value, (dict, list)):
        return json.dumps(value, indent=2, ensure_ascii=False)

    return str(value)


def pretty_name(value):
    return str(value or "Unknown").replace(".", " ").replace(
        "_", " "
    ).title()


def show_status(status):
    status = str(status or "unknown").lower()

    if status in ("approved", "passed", "success"):
        st.success(f"Status: {pretty_name(status)}")

    elif status in ("rejected", "failed"):
        st.error(f"Status: {pretty_name(status)}")

    elif status in (
        "awaiting_human_review",
        "needs_review",
        "pending",
        "review_pending",
    ):
        st.warning(f"Status: {pretty_name(status)}")

    else:
        st.info(f"Status: {pretty_name(status)}")


def show_evidence(value):
    safe_value = html.escape(readable(value))
    st.markdown(
        f'<div class="evidence">{safe_value}</div>',
        unsafe_allow_html=True,
    )


# ============================================================
# DATABASE
# ============================================================

def db_connection():
    return sqlite3.connect(DB_PATH)


def get_projects():
    if not DB_PATH.exists():
        return []

    with db_connection() as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            "SELECT * FROM projects ORDER BY rowid DESC"
        ).fetchall()

    return [dict(row) for row in rows]


def get_project(project_id):
    if not project_id:
        return None

    with db_connection() as conn:
        conn.row_factory = sqlite3.Row
        row = conn.execute(
            "SELECT * FROM projects WHERE id = ?",
            (project_id,),
        ).fetchone()

    return dict(row) if row else None


def get_project_records(table, project_id):
    if table not in {"requirements", "recommendations"}:
        return []

    if not project_id:
        return []

    with db_connection() as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            f"SELECT * FROM {table} WHERE project_id = ?",
            (project_id,),
        ).fetchall()

    return [dict(row) for row in rows]


def get_workflow(project_id):
    project = get_project(project_id)

    if not project:
        return {}

    return safe_json(project.get("workflow_data"), {})


# ============================================================
# API
# ============================================================

def api_get(path):
    response = requests.get(
        f"{API_URL}{path}",
        timeout=60,
    )
    response.raise_for_status()
    return response.json()


def api_post(path, data=None, files=None):
    response = requests.post(
        f"{API_URL}{path}",
        json=data,
        files=files,
        timeout=300,
    )
    response.raise_for_status()
    return response.json()


def api_error(exc):
    st.error("The request could not be completed.")

    response = getattr(exc, "response", None)

    if response is not None:
        try:
            detail = response.json().get("detail", response.text)
        except ValueError:
            detail = response.text

        st.error(str(detail))
    else:
        st.error(str(exc))


# ============================================================
# SIDEBAR
# ============================================================

try:
    projects = get_projects()
except sqlite3.Error as exc:
    st.error(f"Could not read the project database: {exc}")
    st.stop()

st.sidebar.markdown(
    '<div style="font-size:25px;font-weight:800;color:white;">'
    '🛡️ INSURIX AI</div>',
    unsafe_allow_html=True,
)

st.sidebar.caption("Insurance Implementation Workspace")
st.sidebar.divider()

pages = {
    "Dashboard": "📊",
    "Upload Policy": "📄",
    "Requirements": "🔍",
    "Configuration Recommendations": "⚙️",
    "Quality & Validation": "✅",
    "Human Review": "👤",
    "Audit History": "📜",
}

selected_page = st.sidebar.radio(
    "WORKSPACE",
    list(pages.keys()),
    format_func=lambda x: f"{pages[x]}  {x}",
    key="selected_page",
)

st.sidebar.divider()

project_map = {
    str(p["id"]): p
    for p in projects
}

if projects:
    project_ids = list(project_map.keys())

    default_project = st.session_state.get("active_project")

    if default_project not in project_ids:
        default_project = project_ids[0]

    selected_project_id = st.sidebar.selectbox(
        "SELECT POLICY PROJECT",
        project_ids,
        index=project_ids.index(default_project),
        format_func=lambda x: (
            f"{project_map[x].get('document_name') or project_map[x].get('name') or 'Policy'} "
            f"({project_map[x].get('status', 'unknown')})"
        ),
        key="project_selector",
    )

    st.session_state["active_project"] = selected_project_id

else:
    selected_project_id = None
    st.sidebar.info("No policy projects found yet.")

st.sidebar.divider()
st.sidebar.caption("AI-powered policy analysis")
st.sidebar.caption("RAG • LangGraph • Human Review")
st.sidebar.caption("Version 1.0")


# ============================================================
# HEADER
# ============================================================

st.markdown(
    '<div class="brand">🛡️ INSURIX AI</div>',
    unsafe_allow_html=True,
)

st.markdown(
    '<div class="tagline">'
    'Agentic Insurance Implementation & Configuration Copilot'
    '</div>',
    unsafe_allow_html=True,
)

st.write("")


# ============================================================
# DASHBOARD
# ============================================================

if selected_page == "Dashboard":

    st.title("Insurance Workspace")

    st.write(
        "Monitor policy implementation, AI analysis results, "
        "configuration quality, and human review."
    )

    # --------------------------------------------------------
    # Overall project statistics
    # --------------------------------------------------------

    total = len(projects)

    awaiting = sum(
        p.get("status") == "awaiting_human_review"
        for p in projects
    )

    approved = sum(
        p.get("status") == "approved"
        for p in projects
    )

    rejected = sum(
        p.get("status") == "rejected"
        for p in projects
    )

    c1, c2, c3, c4 = st.columns(4)

    c1.metric("Total Projects", total)
    c2.metric("Awaiting Review", awaiting)
    c3.metric("Approved", approved)
    c4.metric("Rejected", rejected)

    st.divider()

    # --------------------------------------------------------
    # Selected project overview
    # --------------------------------------------------------

    st.subheader("Selected Project Overview")

    if not selected_project_id:

        st.info("Upload a policy to get started.")

    else:

        project = get_project(selected_project_id)
        workflow = get_workflow(selected_project_id)

        if not project:
            st.warning("Project information could not be found.")

        else:

            extraction = workflow.get("extraction_result") or {}
            recommendation_result = (
                workflow.get("recommendation_result") or {}
            )
            quality = workflow.get("quality_report") or {}
            validation = workflow.get("validation_report") or {}

            if not isinstance(extraction, dict):
                extraction = {}

            if not isinstance(recommendation_result, dict):
                recommendation_result = {}

            if not isinstance(quality, dict):
                quality = {}

            if not isinstance(validation, dict):
                validation = {}

            requirements = extraction.get("requirements", [])

            recommendations = recommendation_result.get(
                "recommendations", []
            )

            audit_events = workflow.get("audit_events", [])

            document_name = (
                project.get("document_name")
                or project.get("name")
                or "Insurance Policy"
            )

            project_status = project.get("status", "unknown")

            with st.container(border=True):

                st.markdown(f"### 📄 {document_name}")

                st.caption(
                    f"Project ID: {selected_project_id}"
                )

                col1, col2 = st.columns(2)

                with col1:
                    st.markdown("**Workflow Status**")
                    show_status(project_status)

                with col2:
                    st.markdown("**Human Review**")
                    show_status(
                        workflow.get("review_decision", "pending")
                    )

            # ------------------------------------------------
            # Project metrics
            # ------------------------------------------------

            st.markdown("### AI Analysis Summary")

            m1, m2, m3, m4 = st.columns(4)

            m1.metric(
                "Requirements",
                len(requirements),
            )

            m2.metric(
                "Recommendations",
                len(recommendations),
            )

            m3.metric(
                "Quality Score",
                f"{quality.get('score', 0)}%",
            )

            m4.metric(
                "Audit Events",
                len(audit_events),
            )

            # ------------------------------------------------
            # Quality and validation
            # ------------------------------------------------

            st.divider()

            left, right = st.columns(2)

            with left:

                st.markdown("### Recommendation Quality")

                score = quality.get("score", 0)

                try:
                    score = float(score)
                except (ValueError, TypeError):
                    score = 0

                st.progress(
                    min(max(score / 100, 0), 1)
                )

                st.markdown(
                    f"**{score:.2f}% evidence support score**"
                )

                st.caption(
                    f"Supported: "
                    f"{len(quality.get('supported_recommendations', []))}"
                )

                st.caption(
                    f"Needs clarification: "
                    f"{len(quality.get('clarification_required', []))}"
                )

            with right:

                st.markdown("### Business Rule Validation")

                if validation.get("is_valid") is True:
                    st.success("All validation checks passed.")

                elif validation.get("is_valid") is False:
                    st.warning(
                        "Some business rules require clarification."
                    )

                else:
                    st.info("Validation information unavailable.")

                issues = validation.get("issues", [])

                st.metric(
                    "Validation Issues",
                    len(issues),
                )

            # ------------------------------------------------
            # Important decision information
            # ------------------------------------------------

            st.divider()

            st.markdown("### Review Summary")

            review_decision = workflow.get(
                "review_decision",
                "pending",
            )

            if review_decision == "approved":

                st.success(
                    "The project was approved by an authorized reviewer."
                )

                st.caption(
                    "Approval does not automatically resolve missing "
                    "business information or validation issues."
                )

            elif review_decision == "rejected":

                st.error("The project was rejected.")

            else:

                st.warning("The project is awaiting human review.")

            reviewer = workflow.get("reviewer_name")

            if reviewer:
                st.write(f"**Reviewer:** {reviewer}")

            feedback = workflow.get("reviewer_feedback")

            if feedback:
                st.write(f"**Review comments:** {feedback}")

            # ------------------------------------------------
            # Recent audit activity
            # ------------------------------------------------

            st.divider()

            st.markdown("### Recent Workflow Activity")

            if audit_events:

                for event in reversed(audit_events):

                    event_type = pretty_name(
                        event.get("event_type")
                    )

                    details = event.get("details") or {}

                    with st.container(border=True):

                        st.markdown(f"**{event_type}**")

                        st.caption(
                            f"Execution: "
                            f"{pretty_name(event.get('execution_status'))}"
                        )

                        st.caption(
                            f"Date: {event.get('created_at', 'Not available')}"
                        )

            else:

                st.info("No audit events are available.")

    # --------------------------------------------------------
    # All projects
    # --------------------------------------------------------

    st.divider()

    st.subheader("All Policy Projects")

    if not projects:

        st.info(
            "No policies uploaded yet. Select Upload Policy to begin."
        )

    for p in projects:

        pid = str(p.get("id"))

        name = (
            p.get("document_name")
            or p.get("name")
            or "Insurance Policy"
        )

        with st.container(border=True):

            left, right = st.columns([4, 1])

            with left:

                st.markdown(f"### {name}")

                st.caption(f"Project reference: {pid}")

                show_status(p.get("status"))

            with right:

                if st.button(
                    "Open Project",
                    key=f"open_{pid}",
                    use_container_width=True,
                ):

                    st.session_state["active_project"] = pid
                    st.session_state["pending_page"] = "Requirements"

                    st.rerun()

# ============================================================
# UPLOAD POLICY
# ============================================================

elif selected_page == "Upload Policy":

    st.title("Upload Insurance Policy")

    st.write(
        "Upload your own insurance policy document. "
        "Insurix AI will extract requirements, validate business "
        "rules, and prepare configuration recommendations."
    )

    st.subheader("Analysis Process")

    steps = [
        ("1. Read the policy",
         "The document is indexed and relevant evidence is retrieved."),
        ("2. Extract requirements",
         "Coverage, eligibility, exclusions, claims and billing rules are identified."),
        ("3. Validate business rules",
         "Missing values, ambiguities and conflicts are checked."),
        ("4. Generate recommendations",
         "Proposed system configurations are prepared using policy evidence."),
        ("5. Human review",
         "An authorized reviewer makes the final decision."),
    ]

    for title, description in steps:
        with st.container(border=True):
            st.markdown(f"**{title}**")
            st.write(description)

    st.divider()

    uploaded_file = st.file_uploader(
        "Choose your policy document",
        type=["pdf", "txt"],
        key="policy_uploader",
    )

    if uploaded_file:
        st.success(f"Selected file: {uploaded_file.name}")

    if st.button(
        "Upload and Analyze Policy",
        type="primary",
        disabled=uploaded_file is None,
        use_container_width=True,
    ):

        try:
            with st.spinner("Uploading policy document..."):

                upload_result = api_post(
                    "/projects/upload",
                    files={
                        "file": (
                            uploaded_file.name,
                            uploaded_file.getvalue(),
                            uploaded_file.type or "application/octet-stream",
                        )
                    },
                )

            project_id = upload_result.get("project_id")

            if not project_id:
                st.error("The server did not return a project ID.")
                st.json(upload_result)

            else:
                st.session_state["active_project"] = project_id

                st.success("Policy uploaded successfully.")

                with st.spinner(
                    "AI agents are analyzing the policy. Please wait..."
                ):
                    process_result = api_post(
                        f"/projects/{project_id}/process"
                    )

                st.success("Policy analysis request completed.")

                st.write("Project reference:", project_id)

                st.write(
                    "Current status:",
                    pretty_name(
                        process_result.get("status", "completed")
                    ),
                )

                st.session_state["pending_page"] = "Requirements"

                st.info(
                    "Your policy has been processed. "
                    "You can now explore the extracted requirements."
                )

                st.rerun()

        except requests.RequestException as exc:
            api_error(exc)


# ============================================================
# REQUIREMENTS
# ============================================================

elif selected_page == "Requirements":

    st.title("Policy Requirements")

    st.write(
        "These are the insurance rules identified from "
        "the uploaded policy document."
    )

    if not selected_project_id:

        st.warning("Please upload or select a policy project.")

    else:

        requirements = get_project_records(
            "requirements",
            selected_project_id,
        )

        st.metric("Requirements Identified", len(requirements))

        if not requirements:
            st.info(
                "No requirements have been extracted for this project yet."
            )

        for index, item in enumerate(requirements, start=1):

            category = pretty_name(item.get("category", "General"))
            description = item.get(
                "description",
                "No description available.",
            )

            with st.container(border=True):

                st.markdown(f"### {index}. {category}")
                st.write(description)

                col1, col2 = st.columns(2)

                with col1:
                    st.caption(
                        "Priority: "
                        + pretty_name(
                            item.get("priority", "Not specified")
                        )
                    )

                with col2:
                    st.caption(
                        "AI confidence: "
                        + readable(item.get("confidence"))
                    )

                quote = item.get("source_quote")

                if quote:
                    st.markdown("**Policy Evidence**")
                    show_evidence(f'"{quote}"')

                reference = item.get("source_reference")

                if reference:
                    st.caption(
                        f"Document reference: {reference}"
                    )


# ============================================================
# CONFIGURATION RECOMMENDATIONS
# ============================================================

elif selected_page == "Configuration Recommendations":

    st.title("Configuration Recommendations")

    st.write(
        "The AI translates policy requirements into proposed "
        "system settings. Each recommendation includes an explanation "
        "and supporting evidence."
    )

    if not selected_project_id:

        st.warning("Please select a policy project.")

    else:

        recommendations = get_project_records(
            "recommendations",
            selected_project_id,
        )

        st.metric(
            "Recommendations Generated",
            len(recommendations),
        )

        if not recommendations:
            st.info("No recommendations are available yet.")

        for index, item in enumerate(recommendations, start=1):

            config_item = item.get(
                "configuration_item",
                "Configuration item",
            )

            proposed_value = item.get("proposed_value")

            rationale = item.get(
                "rationale",
                "No explanation available.",
            )

            evidence = safe_json(item.get("evidence"), [])
            references = safe_json(
                item.get("source_references"),
                [],
            )

            if isinstance(evidence, str):
                evidence = [evidence]

            if isinstance(references, str):
                references = [references]

            quality_status = item.get(
                "quality_status",
                "pending",
            )

            review_status = item.get(
                "review_status",
                "pending",
            )

            with st.container(border=True):

                st.markdown(
                    f"### {index}. {pretty_name(config_item)}"
                )

                a, b = st.columns(2)

                with a:
                    st.caption("PROPOSED SYSTEM VALUE")
                    st.markdown(
                        f"**{readable(proposed_value)}**"
                    )

                with b:
                    st.caption("QUALITY STATUS")
                    show_status(quality_status)

                st.markdown("**Why is this recommended?**")
                st.write(rationale)

                if evidence:
                    st.markdown("**Supporting Policy Evidence**")

                    for evidence_item in evidence:
                        show_evidence(evidence_item)

                if references:
                    st.caption(
                        "Evidence references: "
                        + ", ".join(map(str, references))
                    )

                if item.get("requires_business_confirmation"):
                    st.warning(
                        "Business confirmation is required before "
                        "this configuration can be finalized."
                    )

                st.caption(
                    "Human review: "
                    + pretty_name(review_status)
                )


# ============================================================
# QUALITY AND VALIDATION
# ============================================================

elif selected_page == "Quality & Validation":

    st.title("Quality & Business Rule Validation")

    st.write(
        "Understand which recommendations are supported by the policy, "
        "which lack evidence, and which require business clarification."
    )

    if not selected_project_id:

        st.warning("Please select a policy project.")

    else:

        workflow = get_workflow(selected_project_id)

        quality = workflow.get("quality_report") or {}
        validation = workflow.get("validation_report") or {}

        if not isinstance(quality, dict):
            quality = {}

        if not isinstance(validation, dict):
            validation = {}

        supported = quality.get(
            "supported_recommendations",
            [],
        ) or []

        unsupported = quality.get(
            "unsupported_recommendations",
            [],
        ) or []

        clarification = quality.get(
            "clarification_required",
            [],
        ) or []

        missing_evidence = quality.get(
            "missing_evidence",
            [],
        ) or []

        total = (
            len(supported)
            + len(unsupported)
            + len(clarification)
        )

        raw_score = quality.get(
            "quality_score",
            quality.get(
                "score",
                quality.get("quality_percentage"),
            ),
        )

        if raw_score is None:
            score = (
                round((len(supported) / total) * 100, 2)
                if total else 0
            )
        else:
            try:
                score = float(raw_score)
            except (ValueError, TypeError):
                score = 0

        st.subheader("Recommendation Quality")

        c1, c2, c3 = st.columns(3)

        c1.metric("Supported by Policy", len(supported))
        c2.metric("Unsupported", len(unsupported))
        c3.metric("Needs Clarification", len(clarification))

        st.divider()

        st.markdown("### Evidence Support")

        st.progress(
            min(max(score / 100, 0.0), 1.0)
        )

        st.markdown(
            f"**{score:.2f}% evidence support score**"
        )

        if supported:

            st.markdown("### Supported Recommendations")

            for item in supported:
                st.success(
                    f"{pretty_name(item)} — supporting policy evidence found."
                )

        if unsupported:

            st.markdown("### Unsupported Recommendations")

            for item in unsupported:
                st.warning(
                    f"{pretty_name(item)} — evidence is insufficient."
                )

        if clarification:

            st.markdown("### Business Clarification Required")

            for item in clarification:
                st.warning(
                    f"{pretty_name(item)} — additional information "
                    "or a business decision is needed."
                )

        if missing_evidence:

            st.markdown("### Missing Policy Evidence")

            for item in missing_evidence:
                st.write(f"- {readable(item)}")

        st.divider()

        st.subheader("Business Rule Validation")

        is_valid = validation.get("is_valid")

        if is_valid is True:
            st.success(
                "The extracted requirements passed business rule validation."
            )

        elif is_valid is False:
            st.warning(
                "Some requirements need attention before configuration "
                "can be finalized."
            )

        else:
            st.info("Validation information is not available.")

        issues = validation.get("issues", []) or []

        if issues:

            st.markdown("### Issues Identified")

            for index, issue in enumerate(issues, start=1):

                if isinstance(issue, dict):

                    description = issue.get(
                        "description",
                        issue.get("message", readable(issue)),
                    )

                    severity = issue.get(
                        "severity",
                        "Review",
                    )

                    issue_type = pretty_name(
                        issue.get(
                            "issue_type",
                            "Business rule",
                        )
                    )

                    with st.container(border=True):

                        st.markdown(
                            f"**Issue {index}: {issue_type}**"
                        )

                        st.write(description)

                        st.caption(
                            f"Severity: {pretty_name(severity)}"
                        )

                        if issue.get("suggested_question"):
                            st.info(
                                "Suggested question: "
                                + str(issue["suggested_question"])
                            )

                else:
                    st.write(
                        f"{index}. {readable(issue)}"
                    )

        else:
            st.success("No validation issues were reported.")

        st.caption(
            "AI evidence support does not mean automatic approval. "
            "The final decision belongs to an authorized human reviewer."
        )


# ============================================================
# HUMAN REVIEW
# ============================================================

elif selected_page == "Human Review":

    st.title("Human Review & Approval")

    st.write(
        "Review the proposed configurations before accepting "
        "them for implementation. The final decision remains "
        "with the authorized reviewer."
    )

    if not selected_project_id:

        st.warning("Please select a policy project.")

    else:

        project = get_project(selected_project_id)

        if project:

            st.subheader("Selected Policy")

            with st.container(border=True):

                st.write(
                    "**Document:**",
                    project.get("document_name")
                    or project.get("name"),
                )

                st.write(
                    "**Project reference:**",
                    selected_project_id,
                )

                show_status(project.get("status"))

        recommendations = get_project_records(
            "recommendations",
            selected_project_id,
        )

        st.subheader("Review Proposed Configurations")

        if recommendations:

            for item in recommendations:

                with st.container(border=True):

                    st.markdown(
                        "### "
                        + pretty_name(
                            item.get("configuration_item")
                        )
                    )

                    st.write(
                        "**Proposed value:**",
                        readable(item.get("proposed_value")),
                    )

                    st.write(
                        "**Explanation:**",
                        readable(item.get("rationale")),
                    )

                    st.caption(
                        "Quality: "
                        + pretty_name(
                            item.get("quality_status", "pending")
                        )
                        + " | Review: "
                        + pretty_name(
                            item.get("review_status", "pending")
                        )
                    )

        else:
            st.info(
                "There are no recommendations to review."
            )

        st.divider()

        if project and project.get("status") in (
            "approved",
            "rejected",
        ):

            st.info(
                "This project already has a final decision: "
                + pretty_name(project.get("status"))
            )

        else:

            st.subheader("Submit Final Review")

            st.warning(
                "Approving accepts the current project recommendations. "
                "Rejecting records the project as rejected. "
                "Review the evidence before submitting."
            )

            with st.form("review_form"):

                reviewer_name = st.text_input(
                    "Reviewer Name",
                    placeholder="Enter reviewer name",
                )

                decision = st.radio(
                    "Your Decision",
                    ["approved", "rejected"],
                    format_func=lambda x: (
                        "Approve Recommendations"
                        if x == "approved"
                        else "Reject Recommendations"
                    ),
                )

                feedback = st.text_area(
                    "Review Comments",
                    placeholder=(
                        "Explain your decision or mention required changes."
                    ),
                )

                submitted = st.form_submit_button(
                    "Submit Final Review",
                    type="primary",
                    use_container_width=True,
                )

            if submitted:

                if not reviewer_name.strip():

                    st.error(
                        "Please enter the reviewer name."
                    )

                else:

                    try:

                        with st.spinner(
                            "Submitting your review..."
                        ):

                            result = api_post(
                                f"/projects/{selected_project_id}/review",
                                data={
                                    "decision": decision,
                                    "reviewer_name": reviewer_name.strip(),
                                    "feedback": feedback.strip(),
                                },
                            )

                        st.success(
                            "Review submitted successfully."
                        )

                        st.write(
                            "Result:",
                            pretty_name(
                                result.get("status", "completed")
                            ),
                        )

                        st.rerun()

                    except requests.RequestException as exc:
                        api_error(exc)




# ============================================================
# AUDIT HISTORY
# ============================================================

elif selected_page == "Audit History":

    st.title("📜 Audit History")
    st.caption(
        "Complete execution history of the selected insurance project."
    )

    if not selected_project_id:
        st.info("Please select a project from the sidebar.")

    else:
        try:
            # Fetch audit history directly from backend API
            response = api_get(
                f"/projects/{selected_project_id}/audit"
            )

            # Validate API response
            if not response or not isinstance(response, dict):
                st.error("Unable to retrieve audit history.")
            
            else:
                events = response.get("events", [])

                # Display total event count
                st.metric(
                    "Total Audit Events",
                    response.get("total_events", len(events))
                )

                if not events:
                    st.info("No audit events found for this project.")

                else:
                    # Newest events first
                    events = sorted(
                        events,
                        key=lambda event: event.get("created_at", ""),
                        reverse=True
                    )

                    st.divider()

                    for event in events:

                        event_type = event.get(
                            "event_type", "UNKNOWN EVENT"
                        )

                        execution_status = event.get(
                            "execution_status", "UNKNOWN"
                        )

                        details = event.get("details") or {}

                        with st.expander(
                            f"{event_type} — {execution_status}",
                            expanded=False
                        ):

                            col1, col2 = st.columns(2)

                            with col1:
                                st.write("**Event ID**")
                                st.write(event.get("id", "N/A"))

                                st.write("**Agent**")
                                st.write(
                                    event.get("agent_name", "N/A")
                                )

                            with col2:
                                st.write("**Execution Status**")
                                show_status(execution_status)

                                st.write("**Date and Time**")
                                st.write(
                                    event.get("created_at", "N/A")
                                )

                            st.write("**Event Details**")
                            st.json(details)

        except requests.RequestException as e:
            st.error(f"Unable to load audit history: {e}")

        except Exception as e:
            st.error(f"Unexpected error: {e}")

# ============================================================
# FOOTER
# ============================================================

st.divider()

st.caption(
    "Insurix AI | Agentic Insurance Implementation & Configuration Copilot"
)

st.caption(
    "AI recommendations support insurance implementation. "
    "Final business decisions remain with authorized human reviewers."
)
