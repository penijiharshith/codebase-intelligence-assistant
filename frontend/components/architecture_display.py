import html

import streamlit as st

from components.cards import render_card, render_stat_card


def display_architecture_section(title: str, content: str, icon: str) -> None:
    """Display one architecture section in a consistent card."""
    render_card(
        title=f"{icon} {title}",
        content=content or "No clear signal was detected for this section.",
        variant="default",
    )


def display_tech_stack(
    frontend: dict,
    backend: dict,
    database: dict,
    auth: dict,
) -> None:
    """Display the detected technology stack as compact metrics."""
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        render_stat_card("Frontend", frontend.get("framework") or "Unknown", icon="UI")
    with col2:
        render_stat_card("Backend", backend.get("framework") or "Unknown", icon="API")
    with col3:
        render_stat_card("Database", database.get("type") or "Unknown", icon="DB")
    with col4:
        render_stat_card("Auth", auth.get("method") or "Unknown", icon="Auth")


def display_data_flow_diagram(description: str) -> None:
    """Display a lightweight visual placeholder for data flow."""
    st.markdown(
        """
        <div class="stitch-arch-stage">
            <div class="stitch-arch-node">
                <strong>User Interface</strong>
                <span>Collects user actions</span>
            </div>
            <div class="stitch-arch-node">
                <strong>Application Logic</strong>
                <span>Validates and routes requests</span>
            </div>
            <div class="stitch-arch-node">
                <strong>Data Storage</strong>
                <span>Reads and writes persistent data</span>
            </div>
            <div class="stitch-arch-node">
                <strong>AI Layer</strong>
                <span>Summarizes and retrieves context</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.write(description)


def display_architecture_diagram(summary: dict) -> None:
    """Render a compact architecture flow using detected technologies."""
    frontend = html.escape(summary["frontend"].get("framework") or "Unknown")
    backend = html.escape(summary["backend"].get("framework") or "Unknown")
    database = html.escape(summary["database"].get("type") or "Unknown")
    auth = html.escape(summary["auth"].get("method") or "Unknown")

    st.markdown(
        f"""
        <div class="stitch-arch-stage">
            <div class="stitch-arch-node">
                <strong>{frontend}</strong>
                <span>Frontend</span>
            </div>
            <div class="stitch-arch-node">
                <strong>{backend}</strong>
                <span>Backend</span>
            </div>
            <div class="stitch-arch-node">
                <strong>{database}</strong>
                <span>Database</span>
            </div>
            <div class="stitch-arch-node">
                <strong>{auth}</strong>
                <span>Authentication</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def architecture_to_markdown(summary: dict) -> str:
    """Convert an architecture response to Markdown for copying/export."""
    lines = [
        f"# Architecture Overview: {summary['repo_name']}",
        "",
        f"Generated: {summary['generated_at']}",
        "",
        "## Summary",
        summary["architecture"],
        "",
        "## Frontend",
        _section_line(summary["frontend"], "framework"),
        "",
        "## Backend",
        _section_line(summary["backend"], "framework"),
        "",
        "## Database",
        _section_line(summary["database"], "type"),
        "",
        "## Authentication",
        _section_line(summary["auth"], "method"),
        "",
        "## API Design",
        _section_line(summary["api_style"], "type"),
        "",
        "## Main Data Flow",
        summary["main_flow"],
        "",
        "## Architecture Patterns",
        "\n".join(f"- {pattern}" for pattern in summary["patterns"]),
        "",
        "## Key Files",
        "\n".join(f"- {file_path}" for file_path in summary["key_files"]),
    ]
    return "\n".join(lines)


def architecture_to_pdf_bytes(summary: dict) -> bytes:
    """Create a minimal single-page PDF with architecture text."""
    text = architecture_to_markdown(summary)
    lines = _wrap_text(text, width=82)[:52]
    content_lines = ["BT", "/F1 9 Tf", "50 760 Td", "12 TL"]

    for line in lines:
        content_lines.append(f"({_escape_pdf_text(line)}) Tj")
        content_lines.append("T*")

    content_lines.append("ET")
    content = "\n".join(content_lines).encode("latin-1", errors="replace")
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
        b"/Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
        b"<< /Length " + str(len(content)).encode("ascii") + b" >>\nstream\n" + content + b"\nendstream",
    ]
    pdf = [b"%PDF-1.4\n"]
    offsets = []

    for index, obj in enumerate(objects, start=1):
        offsets.append(sum(len(part) for part in pdf))
        pdf.append(f"{index} 0 obj\n".encode("ascii"))
        pdf.append(obj)
        pdf.append(b"\nendobj\n")

    xref_offset = sum(len(part) for part in pdf)
    pdf.append(f"xref\n0 {len(objects) + 1}\n".encode("ascii"))
    pdf.append(b"0000000000 65535 f \n")

    for offset in offsets:
        pdf.append(f"{offset:010d} 00000 n \n".encode("ascii"))

    pdf.append(
        (
            f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\n"
            f"startxref\n{xref_offset}\n%%EOF\n"
        ).encode("ascii")
    )

    return b"".join(pdf)


def _section_line(section: dict, primary_key: str) -> str:
    primary_value = section.get(primary_key) or "Unknown"
    return f"**{primary_value}**. {section.get('description', '')}"


def _wrap_text(text: str, width: int) -> list[str]:
    wrapped = []

    for raw_line in text.splitlines():
        line = raw_line.strip()

        if not line:
            wrapped.append("")
            continue

        while len(line) > width:
            wrapped.append(line[:width])
            line = line[width:]

        wrapped.append(line)

    return wrapped


def _escape_pdf_text(text: str) -> str:
    return text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
