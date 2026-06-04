import json
import textwrap

import streamlit as st

import api_client
from components.security_display import (
    display_security_summary,
    display_vulnerability_card,
)
from custom_styles import get_global_css, page_header
from ui_helpers import backend_url, repo_names, select_repo, show_api_error


st.markdown(get_global_css(), unsafe_allow_html=True)
st.markdown(
    page_header("Security & Bug Analysis Dashboard", "Review indexed code for security vulnerabilities and risky patterns.", "△"),
    unsafe_allow_html=True,
)

SCAN_OPTIONS = {
    "All Scans": "all_scans",
    "Hardcoded Secrets": "hardcoded_secrets",
    "SQL Injection": "sql_injection",
    "XSS Vulnerabilities": "xss_vulnerabilities",
    "Authentication Issues": "authentication_issues",
    "CORS Issues": "cors_issues",
    "Deserialization": "deserialization",
    "Path Traversal": "path_traversal",
    "Input Validation": "input_validation",
}

SEVERITY_ORDER = ["critical", "high", "medium", "low"]
SEVERITY_LABELS = {
    "critical": "Critical",
    "high": "High",
    "medium": "Medium",
    "low": "Low",
}

OWASP_LINKS = {
    "Broken Access Control": "https://owasp.org/Top10/A01_2021-Broken_Access_Control/",
    "Cryptographic Failures": "https://owasp.org/Top10/A02_2021-Cryptographic_Failures/",
    "Injection": "https://owasp.org/Top10/A03_2021-Injection/",
    "Security Misconfiguration": "https://owasp.org/Top10/A05_2021-Security_Misconfiguration/",
    "Vulnerable Components": "https://owasp.org/Top10/A06_2021-Vulnerable_and_Outdated_Components/",
}


def scan_values(selected_scan_labels: list[str]) -> list[str]:
    if not selected_scan_labels or "All Scans" in selected_scan_labels:
        return ["all_scans"]

    return [SCAN_OPTIONS[label] for label in selected_scan_labels]


def security_report_to_pdf_bytes(scan_result: dict) -> bytes:
    """Build a compact single-page PDF from the security scan result."""
    lines = [
        f"Security Report: {scan_result.get('repo_name', 'repository')}",
        f"Scanned at: {scan_result.get('scanned_at', 'unknown')}",
        f"Risk score: {scan_result.get('risk_score', 0)}/100",
        f"Total vulnerabilities: {scan_result.get('vulnerabilities_found', 0)}",
        "",
    ]

    for vulnerability in scan_result.get("vulnerabilities", [])[:12]:
        lines.extend(
            [
                f"{vulnerability.get('id')} - {vulnerability.get('name')}",
                f"Severity: {vulnerability.get('severity')} | CWE: {vulnerability.get('cwe')}",
                (
                    f"Source: {vulnerability.get('file_path')} "
                    f"lines {vulnerability.get('start_line')}-{vulnerability.get('end_line')}"
                ),
                f"Risk: {vulnerability.get('risk')}",
                "",
            ]
        )

    return _text_to_simple_pdf(lines)


def _text_to_simple_pdf(lines: list[str]) -> bytes:
    escaped_lines = []

    for line in lines[:42]:
        wrapped_lines = textwrap.wrap(line, width=95) or [""]

        for wrapped_line in wrapped_lines:
            escaped = (
                wrapped_line.replace("\\", "\\\\")
                .replace("(", "\\(")
                .replace(")", "\\)")
            )
            escaped_lines.append(escaped)

    content_lines = ["BT", "/F1 10 Tf", "50 780 Td", "14 TL"]

    for line in escaped_lines:
        content_lines.append(f"({line}) Tj")
        content_lines.append("T*")

    content_lines.append("ET")
    content_stream = "\n".join(content_lines).encode("latin-1", errors="replace")
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        (
            b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
            b"/Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>"
        ),
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
        b"<< /Length " + str(len(content_stream)).encode("ascii") + b" >>\nstream\n"
        + content_stream
        + b"\nendstream",
    ]
    pdf = bytearray(b"%PDF-1.4\n")
    offsets = [0]

    for index, obj in enumerate(objects, start=1):
        offsets.append(len(pdf))
        pdf.extend(f"{index} 0 obj\n".encode("ascii"))
        pdf.extend(obj)
        pdf.extend(b"\nendobj\n")

    xref_offset = len(pdf)
    pdf.extend(f"xref\n0 {len(objects) + 1}\n".encode("ascii"))
    pdf.extend(b"0000000000 65535 f \n")

    for offset in offsets[1:]:
        pdf.extend(f"{offset:010d} 00000 n \n".encode("ascii"))

    pdf.extend(
        (
            f"trailer << /Size {len(objects) + 1} /Root 1 0 R >>\n"
            f"startxref\n{xref_offset}\n%%EOF\n"
        ).encode("ascii")
    )

    return bytes(pdf)


try:
    repos_payload = api_client.list_repos(backend_url())
except api_client.APIError as error:
    show_api_error(error)
    st.stop()

repos = repo_names(repos_payload)

if not repos:
    st.info("No repositories imported yet.")
    st.stop()

if "security_scans" not in st.session_state:
    st.session_state["security_scans"] = {}

repo_name = select_repo("Repository", repos, key="security-repo")
controls_col1, controls_col2 = st.columns([3, 1])

with controls_col1:
    selected_scan_labels = st.multiselect(
        "Scan types",
        list(SCAN_OPTIONS),
        default=["All Scans"],
    )

with controls_col2:
    refresh = st.checkbox("Refresh cached scan")

selected_scan_values = scan_values(selected_scan_labels)
cache_key = f"{repo_name}:{','.join(selected_scan_values)}"

if st.button("Run Security Scan", type="primary"):
    try:
        with st.spinner("Scanning for security vulnerabilities..."):
            scan_result = api_client.security_scan(
                backend_url(),
                repo_name=repo_name,
                scan_types=selected_scan_values,
                cache_security_scan=True,
                refresh=refresh,
            )
            st.session_state["security_scans"][cache_key] = scan_result
    except api_client.APIError as error:
        show_api_error(error)

scan_result = st.session_state["security_scans"].get(cache_key)

if not scan_result:
    st.info("Run a scan to inspect indexed code and config files for security issues.")
    st.stop()

st.caption(
    f"Scanned at: {scan_result['scanned_at']} · "
    f"Cache: {scan_result.get('cache_status', 'unknown')}"
)
display_security_summary(scan_result)

export_col1, export_col2 = st.columns(2)

with export_col1:
    st.download_button(
        "Export Security Report JSON",
        json.dumps(scan_result, indent=2),
        file_name=f"{repo_name}-security-report.json",
        mime="application/json",
    )

with export_col2:
    st.download_button(
        "Export Security Report PDF",
        security_report_to_pdf_bytes(scan_result),
        file_name=f"{repo_name}-security-report.pdf",
        mime="application/pdf",
    )

st.subheader("OWASP Top 10 References")

for title, url in OWASP_LINKS.items():
    st.markdown(f"- [{title}]({url})")

vulnerabilities = scan_result.get("vulnerabilities", [])

if not vulnerabilities:
    st.stop()

for severity in SEVERITY_ORDER:
    severity_vulnerabilities = [
        vulnerability
        for vulnerability in vulnerabilities
        if vulnerability.get("severity") == severity
    ]

    if not severity_vulnerabilities:
        continue

    st.subheader(f"{SEVERITY_LABELS[severity]} ({len(severity_vulnerabilities)})")

    for vulnerability in severity_vulnerabilities:
        display_vulnerability_card(vulnerability, repo_name)
