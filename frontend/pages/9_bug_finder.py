import csv
import json
from io import StringIO

import streamlit as st

import api_client
from components.bug_display import display_bug_card, display_bug_summary
from custom_styles import get_global_css, page_header
from ui_helpers import backend_url, repo_names, select_repo, show_api_error


st.markdown(get_global_css(), unsafe_allow_html=True)
st.markdown(
    page_header("Security & Bug Analysis Dashboard", "Scan indexed code for correctness, reliability, and maintainability risks.", "△"),
    unsafe_allow_html=True,
)

FOCUS_OPTIONS = {
    "All Areas": "all_areas",
    "Authentication": "authentication",
    "Database": "database",
    "API Routes": "api_routes",
    "File I/O": "file_io",
    "Error Handling": "error_handling",
}

SEVERITY_ORDER = ["critical", "high", "medium", "low"]
SEVERITY_LABELS = {
    "critical": "Critical",
    "high": "High",
    "medium": "Medium",
    "low": "Low",
}


def focus_values(selected_focus_labels: list[str]) -> list[str]:
    if not selected_focus_labels or "All Areas" in selected_focus_labels:
        return ["all_areas"]

    return [FOCUS_OPTIONS[label] for label in selected_focus_labels]


def bug_report_to_csv(scan_result: dict) -> str:
    output = StringIO()
    writer = csv.writer(output)
    writer.writerow(
        [
            "id",
            "severity",
            "category",
            "file_path",
            "start_line",
            "end_line",
            "description",
            "why",
            "suggested_fix",
        ]
    )

    for bug in scan_result.get("bugs", []):
        writer.writerow(
            [
                bug.get("id", ""),
                bug.get("severity", ""),
                bug.get("category", ""),
                bug.get("file_path", ""),
                bug.get("start_line", ""),
                bug.get("end_line", ""),
                bug.get("description", ""),
                bug.get("why", ""),
                bug.get("suggested_fix", ""),
            ]
        )

    return output.getvalue()


try:
    repos_payload = api_client.list_repos(backend_url())
except api_client.APIError as error:
    show_api_error(error)
    st.stop()

repos = repo_names(repos_payload)

if not repos:
    st.info("No repositories imported yet.")
    st.stop()

if "bug_scans" not in st.session_state:
    st.session_state["bug_scans"] = {}

repo_name = select_repo("Repository", repos, key="bug-finder-repo")
controls_col1, controls_col2 = st.columns([3, 1])

with controls_col1:
    selected_focus_labels = st.multiselect(
        "Focus areas",
        list(FOCUS_OPTIONS),
        default=["All Areas"],
    )

with controls_col2:
    refresh = st.checkbox("Refresh cached scan")

selected_focus_values = focus_values(selected_focus_labels)
cache_key = f"{repo_name}:{','.join(selected_focus_values)}"

if st.button("Scan for Bugs", type="primary"):
    try:
        with st.spinner("Scanning code for likely bugs..."):
            scan_result = api_client.find_bugs(
                backend_url(),
                repo_name=repo_name,
                focus_areas=selected_focus_values,
                cache_bug_scan=True,
                refresh=refresh,
            )
            st.session_state["bug_scans"][cache_key] = scan_result
    except api_client.APIError as error:
        show_api_error(error)

scan_result = st.session_state["bug_scans"].get(cache_key)

if not scan_result:
    st.info("Run a scan to analyze indexed chunks for bugs and reliability risks.")
    st.stop()

st.caption(
    f"Analyzed at: {scan_result['analyzed_at']} · "
    f"Cache: {scan_result.get('cache_status', 'unknown')}"
)
display_bug_summary(scan_result)

export_col1, export_col2, issue_col = st.columns(3)

with export_col1:
    st.download_button(
        "Export Bug Report JSON",
        json.dumps(scan_result, indent=2),
        file_name=f"{repo_name}-bug-report.json",
        mime="application/json",
    )

with export_col2:
    st.download_button(
        "Export Bug Report CSV",
        bug_report_to_csv(scan_result),
        file_name=f"{repo_name}-bug-report.csv",
        mime="text/csv",
    )

with issue_col:
    st.button("Create GitHub Issues", disabled=True)
    st.caption("GitHub issue creation is reserved for a future integration.")

if st.button("Open Security Scanner"):
    st.session_state["selected_repo"] = repo_name
    st.switch_page("pages/10_security.py")

bugs = scan_result.get("bugs", [])

if not bugs:
    st.stop()

for severity in SEVERITY_ORDER:
    severity_bugs = [bug for bug in bugs if bug.get("severity") == severity]

    if not severity_bugs:
        continue

    st.subheader(f"{SEVERITY_LABELS[severity]} ({len(severity_bugs)})")

    for bug in severity_bugs:
        display_bug_card(bug, repo_name)
