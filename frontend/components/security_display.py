from collections import Counter
import html
import re

import streamlit as st

from ui_helpers import copy_button
from theme_config import SEVERITY_COLORS, THEME


SEVERITY_STYLES = {
    "critical": {"label": "Critical", "color": SEVERITY_COLORS["critical"]},
    "high": {"label": "High", "color": SEVERITY_COLORS["high"]},
    "medium": {"label": "Medium", "color": SEVERITY_COLORS["medium"]},
    "low": {"label": "Low", "color": SEVERITY_COLORS["low"]},
}

CATEGORY_LABELS = {
    "hardcoded_secret": "Hardcoded Secret",
    "sql_injection": "SQL Injection",
    "xss": "XSS",
    "authentication_issue": "Authentication Issue",
    "cors_issue": "CORS Issue",
    "deserialization": "Deserialization",
    "path_traversal": "Path Traversal",
    "input_validation": "Input Validation",
    "unvalidated_redirect": "Unvalidated Redirect",
    "insecure_randomness": "Insecure Randomness",
    "weak_hashing": "Weak Hashing",
    "exposed_endpoint": "Exposed Endpoint",
    "dependency_vulnerability": "Dependency Vulnerability",
    "missing_csrf": "Missing CSRF",
    "insecure_serialization": "Insecure Serialization",
}

CATEGORY_TAGS = {
    "hardcoded_secret": "SECRET",
    "sql_injection": "SQL",
    "xss": "XSS",
    "authentication_issue": "AUTH",
    "cors_issue": "CORS",
    "deserialization": "DESER",
    "path_traversal": "PATH",
    "input_validation": "INPUT",
    "unvalidated_redirect": "REDIR",
    "insecure_randomness": "RAND",
    "weak_hashing": "HASH",
    "exposed_endpoint": "ENDPOINT",
    "dependency_vulnerability": "DEPENDENCY",
    "missing_csrf": "CSRF",
    "insecure_serialization": "SERIAL",
}


def display_security_summary(vulnerabilities: dict) -> None:
    """Show vulnerability totals, severity counts, and risk score."""
    total = vulnerabilities.get("vulnerabilities_found", 0)
    critical = vulnerabilities.get("critical", 0)
    risk_score = int(vulnerabilities.get("risk_score", 0))

    if critical:
        st.error(f"{critical} critical vulnerability/vulnerabilities detected.")
    elif total:
        st.warning(f"{total} potential vulnerability/vulnerabilities detected.")
    else:
        st.success("No clear security vulnerabilities were found in this scan.")

    col1, col2, col3, col4, col5 = st.columns(5)
    col1.metric("Total", total)
    col2.metric("Critical", critical)
    col3.metric("High", vulnerabilities.get("high", 0))
    col4.metric("Medium", vulnerabilities.get("medium", 0))
    col5.metric("Low", vulnerabilities.get("low", 0))

    risk_score_indicator(risk_score)

    file_counts = Counter(
        vulnerability["file_path"]
        for vulnerability in vulnerabilities.get("vulnerabilities", [])
    )

    if file_counts:
        st.subheader("Most Vulnerable Files")

        for file_path, count in file_counts.most_common(5):
            st.caption(f"{file_path}: {count} finding(s)")


def display_vulnerability_card(vuln: dict, repo_name: str) -> None:
    """Render one expandable vulnerability with source navigation and fix copy."""
    file_path = vuln.get("file_path", "unknown")
    start_line = vuln.get("start_line", 1)
    end_line = vuln.get("end_line", start_line)

    with st.expander(vuln.get("name", "Security Finding")):
        st.markdown(
            " ".join(
                [
                    severity_badge_security(vuln.get("severity", "medium")),
                    category_tag(vuln.get("category", "input_validation")),
                ]
            ),
            unsafe_allow_html=True,
        )
        st.markdown(cwe_link(vuln.get("cwe", "N/A")))
        st.caption(f"{file_path} lines {start_line}-{end_line}")

        if st.button("Open in File Browser", key=f"security-open-{vuln.get('id')}-{file_path}"):
            st.session_state["selected_repo"] = repo_name
            st.session_state["selected_file_path"] = file_path
            st.switch_page("pages/3_files.py")

        st.markdown("**Description**")
        st.write(vuln.get("description", "No description provided."))

        st.markdown("**Risk**")
        st.write(vuln.get("risk", "Risk was not explained."))

        st.markdown("**How to Fix**")
        fix = vuln.get("fix", "Review and harden this code path.")
        st.code(fix, language="text")
        copy_button(
            "Copy fix",
            fix,
            key=f"copy-security-fix-{vuln.get('id')}",
        )


def severity_badge_security(severity: str) -> str:
    """Return a color-coded security severity badge as HTML."""
    normalized_severity = (severity or "medium").lower()
    style = SEVERITY_STYLES.get(normalized_severity, SEVERITY_STYLES["medium"])

    return _badge(
        label=style["label"],
        color=style["color"],
    )


def cwe_link(cwe_id: str) -> str:
    """Return a clickable CWE reference when the id is available."""
    cleaned_cwe = (cwe_id or "N/A").strip().upper()
    match = re.match(r"CWE-(\d+)", cleaned_cwe)

    if not match:
        return "**CWE:** N/A"

    cwe_number = match.group(1)
    return f"**CWE:** [{cleaned_cwe}](https://cwe.mitre.org/data/definitions/{cwe_number}.html)"


def risk_score_indicator(score: int) -> None:
    """Display the 0-100 security risk score."""
    normalized_score = max(0, min(int(score), 100))

    if normalized_score >= 70:
        label = f"Risk score {normalized_score}/100 - high"
    elif normalized_score >= 30:
        label = f"Risk score {normalized_score}/100 - moderate"
    else:
        label = f"Risk score {normalized_score}/100 - low"

    st.progress(normalized_score / 100, text=label)


def category_tag(category: str) -> str:
    """Return a compact vulnerability category tag."""
    normalized_category = (category or "input_validation").lower()
    label = CATEGORY_LABELS.get(
        normalized_category,
        normalized_category.replace("_", " ").title(),
    )
    tag = CATEGORY_TAGS.get(normalized_category, "SEC")

    return _badge(
        label=f"{tag} {label}",
        color=THEME["primary"],
    )


def _badge(label: str, color: str) -> str:
    safe_label = html.escape(label)

    return (
        f'<span class="cia-badge" title="{safe_label}" '
        f'style="background:{color}24;border:1px solid {color}55;color:{color};'
        "border-radius:20px;display:inline-block;font-size:0.78rem;"
        "font-weight:700;margin-right:0.35rem;padding:0.18rem 0.5rem;"
        f'">{safe_label}</span>'
    )
