import html

import streamlit as st

import api_client
from custom_styles import get_global_css, page_header, stat_card
from theme_config import THEME as T
from ui_helpers import backend_url, copy_button, repo_names, select_repo, show_api_error


st.markdown(get_global_css(), unsafe_allow_html=True)
st.markdown(
    page_header("Documentation & Setup Guide Generator", "Create polished project documentation from indexed code.", "▣"),
    unsafe_allow_html=True,
)

TEMPLATE_OPTIONS = {
    "Comprehensive": "comprehensive",
    "Quick Start": "quick_start",
    "API Documentation": "api_documentation",
}


def markdown_to_basic_html(markdown_text: str) -> str:
    """Convert Markdown preview content to a lightweight downloadable HTML file."""
    body_lines = []
    in_code_block = False
    code_lines = []
    list_open = False

    for raw_line in markdown_text.splitlines():
        line = raw_line.rstrip()

        if line.startswith("```"):
            if in_code_block:
                body_lines.append(
                    "<pre><code>"
                    + html.escape("\n".join(code_lines))
                    + "</code></pre>"
                )
                code_lines = []
                in_code_block = False
            else:
                if list_open:
                    body_lines.append("</ul>")
                    list_open = False
                in_code_block = True
            continue

        if in_code_block:
            code_lines.append(line)
            continue

        if line.startswith("#"):
            if list_open:
                body_lines.append("</ul>")
                list_open = False
            level = min(len(line) - len(line.lstrip("#")), 6)
            text = html.escape(line.lstrip("#").strip())
            body_lines.append(f"<h{level}>{text}</h{level}>")
        elif line.startswith("- "):
            if not list_open:
                body_lines.append("<ul>")
                list_open = True
            body_lines.append(f"<li>{html.escape(line[2:])}</li>")
        elif line.strip():
            if list_open:
                body_lines.append("</ul>")
                list_open = False
            body_lines.append(f"<p>{html.escape(line)}</p>")
        elif list_open:
            body_lines.append("</ul>")
            list_open = False

    if in_code_block:
        body_lines.append(
            "<pre><code>"
            + html.escape("\n".join(code_lines))
            + "</code></pre>"
        )

    if list_open:
        body_lines.append("</ul>")

    return "\n".join(
        [
            "<!doctype html>",
            '<html lang="en">',
            "<head>",
            '<meta charset="utf-8">',
            "<title>Generated README</title>",
            f"<style>body{{font-family:Arial,sans-serif;line-height:1.6;max-width:920px;margin:40px auto;padding:0 20px;background:{T['bg']};color:{T['text']}}}pre{{background:{T['surface_elevated']};padding:16px;overflow:auto;border-radius:6px}}code{{font-family:SFMono-Regular,Consolas,monospace}}</style>",
            "</head>",
            "<body>",
            *body_lines,
            "</body>",
            "</html>",
        ]
    )


def format_section_label(section: str) -> str:
    return section.replace("_", " ").title()


def slugify(section: str) -> str:
    return section.replace("_", "-").lower()


try:
    repos_payload = api_client.list_repos(backend_url())
except api_client.APIError as error:
    show_api_error(error)
    st.stop()

repos = repo_names(repos_payload)

if not repos:
    st.info("No repositories imported yet.")
    st.stop()

if "readme_results" not in st.session_state:
    st.session_state["readme_results"] = {}

repo_name = select_repo("Repository", repos, key="readme-repo")

settings_col1, settings_col2 = st.columns([2, 1])

with settings_col1:
    selected_template_label = st.selectbox(
        "Template",
        list(TEMPLATE_OPTIONS),
        key="readme-template-label",
    )

with settings_col2:
    refresh = st.checkbox("Refresh cached README")

template = TEMPLATE_OPTIONS[selected_template_label]
cache_key = f"{repo_name}:{template}"

generate_col, save_col = st.columns([1, 1])

with generate_col:
    if st.button("Generate README", type="primary"):
        try:
            with st.spinner("Writing README draft..."):
                result = api_client.generate_readme(
                    backend_url(),
                    repo_name=repo_name,
                    template=template,
                    cache_readme=True,
                    refresh=refresh,
                )
                st.session_state["readme_results"][cache_key] = result
        except api_client.APIError as error:
            show_api_error(error)

result = st.session_state["readme_results"].get(cache_key)

with save_col:
    save_clicked = st.button("Save to repo", disabled=result is None)

if save_clicked:
    try:
        with st.spinner("Saving GENERATED_README.md..."):
            export_result = api_client.export_readme(
                backend_url(),
                repo_name=repo_name,
                export_format="md",
            )
        st.success(export_result["message"])
    except api_client.APIError as error:
        show_api_error(error)

if not result:
    st.info("Generate a README to preview documentation for this repository.")
    st.stop()

readme_content = result["readme_content"]
html_content = markdown_to_basic_html(readme_content)

meta_col1, meta_col2, meta_col3 = st.columns(3)
meta_col1.markdown(stat_card("Template", selected_template_label, "Template"), unsafe_allow_html=True)
meta_col2.markdown(stat_card("Sections", str(len(result.get("sections", []))), "Sections"), unsafe_allow_html=True)
meta_col3.markdown(stat_card("Cache", result.get("cache_status", "unknown"), "Cache"), unsafe_allow_html=True)
st.caption(f"Generated at: {result['generated_at']}")

action_col1, action_col2, action_col3 = st.columns(3)

with action_col1:
    copy_button(
        "Copy README to clipboard",
        readme_content,
        key=f"copy-readme-{cache_key}",
    )

with action_col2:
    st.download_button(
        "Download .md",
        readme_content,
        file_name=f"{repo_name}-README.md",
        mime="text/markdown",
    )

with action_col3:
    st.download_button(
        "Download .html",
        html_content,
        file_name=f"{repo_name}-README.html",
        mime="text/html",
    )

if st.button("Open Setup Guide"):
    st.session_state["selected_repo"] = repo_name
    st.switch_page("pages/11_setup_guide.py")

preview_tab, raw_tab, sections_tab = st.tabs(["Preview", "Raw", "Sections"])

with preview_tab:
    st.markdown(readme_content)

with raw_tab:
    st.code(readme_content, language="markdown")

with sections_tab:
    sections = result.get("sections", [])

    if not sections:
        st.info("No sections were detected in the generated README.")
    else:
        for section in sections:
            st.markdown(f"- [{format_section_label(section)}](#{slugify(section)})")

    st.divider()
    st.write("Detected content flags")
    st.checkbox(
        "Includes setup instructions",
        value=bool(result.get("includes_setup")),
        disabled=True,
    )
    st.checkbox(
        "Includes API documentation",
        value=bool(result.get("includes_api_docs")),
        disabled=True,
    )
