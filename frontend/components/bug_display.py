from collections import Counter
import html

import streamlit as st

from ui_helpers import copy_button


SEVERITY_STYLES = {
    "critical": {"label": "Critical", "color": "#fecaca", "text": "#7f1d1d"},
    "high": {"label": "High", "color": "#fed7aa", "text": "#7c2d12"},
    "medium": {"label": "Medium", "color": "#fef08a", "text": "#713f12"},
    "low": {"label": "Low", "color": "#bbf7d0", "text": "#14532d"},
}

CATEGORY_LABELS = {
    "null_reference": "Null Reference",
    "type_mismatch": "Type Mismatch",
    "missing_error_handling": "Missing Error Handling",
    "resource_leak": "Resource Leak",
    "race_condition": "Race Condition",
    "off_by_one": "Off By One",
    "hardcoded_value": "Hardcoded Value",
    "missing_validation": "Missing Validation",
    "unhandled_exception": "Unhandled Exception",
    "logic_error": "Logic Error",
    "incorrect_api_usage": "Incorrect API Usage",
    "memory_leak": "Memory Leak",
}

CATEGORY_ICONS = {
    "null_reference": "NULL",
    "type_mismatch": "TYPE",
    "missing_error_handling": "ERR",
    "resource_leak": "LEAK",
    "race_condition": "RACE",
    "off_by_one": "OBO",
    "hardcoded_value": "CONST",
    "missing_validation": "VALID",
    "unhandled_exception": "EXC",
    "logic_error": "LOGIC",
    "incorrect_api_usage": "API",
    "memory_leak": "MEM",
}


def display_bug_summary(bugs: dict) -> None:
    """Show scan totals, severity counts, and high-signal alerts."""
    total_bugs = bugs.get("bugs_found", 0)
    critical = bugs.get("critical", 0)

    if critical:
        st.error(f"{critical} critical bug(s) detected. Review these first.")
    elif total_bugs:
        st.warning(f"{total_bugs} potential bug(s) detected.")
    else:
        st.success("No clear bugs were found in this scan.")

    col1, col2, col3, col4, col5 = st.columns(5)
    col1.metric("Total", total_bugs)
    col2.metric("Critical", critical)
    col3.metric("High", bugs.get("high", 0))
    col4.metric("Medium", bugs.get("medium", 0))
    col5.metric("Low", bugs.get("low", 0))

    file_counts = Counter(bug["file_path"] for bug in bugs.get("bugs", []))

    if file_counts:
        st.subheader("Most Problematic Files")

        for file_path, count in file_counts.most_common(5):
            st.caption(f"{file_path}: {count} issue(s)")


def display_bug_card(bug: dict, repo_name: str) -> None:
    """Render a single expandable bug card with source navigation."""
    severity = bug.get("severity", "medium")
    file_path = bug.get("file_path", "unknown")
    start_line = bug.get("start_line", 1)
    end_line = bug.get("end_line", start_line)

    with st.expander(f"{bug.get('description', 'Potential bug')}"):
        st.markdown(
            " ".join(
                [
                    severity_badge(severity),
                    category_tag(bug.get("category", "logic_error")),
                ]
            ),
            unsafe_allow_html=True,
        )
        st.caption(f"{file_path} lines {start_line}-{end_line}")

        if st.button("Open in File Browser", key=f"bug-open-{bug.get('id')}-{file_path}"):
            st.session_state["selected_repo"] = repo_name
            st.session_state["selected_file_path"] = file_path
            st.switch_page("pages/3_files.py")

        st.markdown("**Why this is a bug**")
        st.write(bug.get("why", "No explanation provided."))

        st.markdown("**Suggested Fix**")
        suggested_fix = bug.get(
            "suggested_fix",
            "Review the surrounding logic and add a targeted fix.",
        )
        st.code(suggested_fix, language="text")
        copy_button(
            "Copy suggested fix",
            suggested_fix,
            key=f"copy-bug-fix-{bug.get('id')}",
        )


def severity_badge(severity: str) -> str:
    """Return a color-coded severity badge as HTML."""
    normalized_severity = (severity or "medium").lower()
    style = SEVERITY_STYLES.get(normalized_severity, SEVERITY_STYLES["medium"])

    return _badge(
        label=style["label"],
        background=style["color"],
        color=style["text"],
    )


def category_tag(category: str) -> str:
    """Return a compact category tag as HTML."""
    normalized_category = (category or "logic_error").lower()
    label = CATEGORY_LABELS.get(
        normalized_category,
        normalized_category.replace("_", " ").title(),
    )
    icon = CATEGORY_ICONS.get(normalized_category, "BUG")

    return _badge(
        label=f"{icon} {label}",
        background="#e2e8f0",
        color="#0f172a",
    )


def _badge(label: str, background: str, color: str) -> str:
    safe_label = html.escape(label)

    return (
        f'<span title="{safe_label}" '
        f'style="background:{background};color:{color};'
        "border-radius:6px;display:inline-block;font-size:0.78rem;"
        "font-weight:700;margin-right:0.35rem;padding:0.18rem 0.5rem;"
        f'">{safe_label}</span>'
    )
