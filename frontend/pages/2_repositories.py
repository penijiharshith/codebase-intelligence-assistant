import html

import streamlit as st

import api_client
from components.cards import render_empty_state, render_stat_card
from custom_styles import get_global_css, page_header
from theme_config import THEME
from ui_helpers import backend_url, show_api_error


def risk_label(score: int) -> str:
    if score >= 70:
        return "High risk"
    if score >= 35:
        return "Medium risk"
    return "Low risk"


def risk_color(score: int) -> str:
    if score >= 70:
        return THEME["danger"]
    if score >= 35:
        return THEME["warning"]
    return THEME["success"]


st.markdown(get_global_css(), unsafe_allow_html=True)
st.markdown(
    page_header("Repositories", "Manage indexed repositories, language filters, and analysis actions.", "▦"),
    unsafe_allow_html=True,
)

try:
    repos_payload = api_client.list_repos(backend_url())
except api_client.APIError as error:
    show_api_error(error)
    st.stop()

repos = repos_payload.get("repos", [])

if not repos:
    render_empty_state(
        "No repositories yet",
        "Import a GitHub repository from Home to unlock chat, search, architecture, and documentation workflows.",
    )
    st.stop()

total_files = sum(repo.get("total_files", 0) for repo in repos)
total_chunks = sum(repo.get("total_chunks", 0) for repo in repos)
total_findings = sum(
    repo.get("bug_count", 0) + repo.get("vulnerability_count", 0)
    for repo in repos
)

metric_col1, metric_col2, metric_col3, metric_col4 = st.columns(4)
with metric_col1:
    render_stat_card("Repositories", repos_payload.get("total_repos", len(repos)), icon="Repos")
with metric_col2:
    render_stat_card("Files", total_files, icon="Files")
with metric_col3:
    render_stat_card("Chunks", total_chunks, icon="Chunks")
with metric_col4:
    render_stat_card("Findings", total_findings, icon="Checks")

filter_col, sort_col, risk_col = st.columns([2, 1, 1])
search_text = filter_col.text_input("Search repositories", placeholder="Filter by name")
sort_by = sort_col.selectbox("Sort by", ["Name", "Files", "Chunks", "Indexed date"])
risk_filter = risk_col.selectbox("Risk", ["All", "Low risk", "Medium risk", "High risk"])

filtered_repos = repos

if search_text.strip():
    needle = search_text.strip().lower()
    filtered_repos = [
        repo for repo in filtered_repos if needle in repo["repo_name"].lower()
    ]

if risk_filter != "All":
    filtered_repos = [
        repo
        for repo in filtered_repos
        if risk_label(int(repo.get("risk_score", 0))) == risk_filter
    ]

if sort_by == "Files":
    filtered_repos = sorted(filtered_repos, key=lambda repo: repo.get("total_files", 0), reverse=True)
elif sort_by == "Chunks":
    filtered_repos = sorted(filtered_repos, key=lambda repo: repo.get("total_chunks", 0), reverse=True)
elif sort_by == "Indexed date":
    filtered_repos = sorted(filtered_repos, key=lambda repo: repo.get("indexed_date") or "", reverse=True)
else:
    filtered_repos = sorted(filtered_repos, key=lambda repo: repo["repo_name"].lower())

if not filtered_repos:
    render_empty_state("No matches", "Try a different repository name or risk filter.")
    st.stop()

columns = st.columns(3)

for index, repo in enumerate(filtered_repos):
    score = int(repo.get("risk_score", 0))
    column = columns[index % 3]

    with column:
        safe_repo_name = html.escape(repo["repo_name"])
        safe_indexed_date = html.escape(repo.get("indexed_date") or "not indexed")
        safe_risk_label = html.escape(risk_label(score))
        st.markdown(
            f"""
            <div class="stitch-repo-card">
                <div style="display:flex;align-items:flex-start;justify-content:space-between;gap:10px;">
                    <div>
                        <div style="
                            align-items:center;
                            background:rgba(34,211,238,0.10);
                            border:1px solid rgba(34,211,238,0.24);
                            border-radius:8px;
                            color:{THEME['accent']};
                            display:inline-flex;
                            font-size:13px;
                            height:30px;
                            justify-content:center;
                            margin-bottom:10px;
                            width:30px;
                        ">□</div>
                        <h3 style="color:{THEME['text']};font-size:15px;margin:0 0 8px;">{safe_repo_name}</h3>
                    </div>
                    <span class="cia-badge" style="background:{THEME['success']}24;color:{THEME['success']};border:1px solid {THEME['success']}55;">Ready</span>
                </div>
                <div style="margin:4px 0 12px;">
                    <span class="cia-badge" style="background:{THEME['info']}22;color:{THEME['info']};border:1px solid {THEME['info']}44;">Indexed</span>
                    <span class="cia-badge" style="background:{risk_color(score)}22;color:{risk_color(score)};border:1px solid {risk_color(score)}44;">{safe_risk_label}</span>
                </div>
                <div style="display:flex;gap:14px;color:{THEME['text_secondary']};font-size:12px;margin-top:12px;">
                    <span>{repo.get('total_files', 0)} Files</span>
                    <span>|</span>
                    <span>{repo.get('total_chunks', 0)} Chunks</span>
                    <span>|</span>
                    <span>Risk {score}</span>
                </div>
                <p class="muted" style="font-size:11px;margin:10px 0 0;">Indexed: {safe_indexed_date}</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

        action_col1, action_col2 = st.columns(2)
        if action_col1.button("Chat", key=f"chat-{repo['repo_name']}", use_container_width=True):
            st.session_state["selected_repo"] = repo["repo_name"]
            st.switch_page("pages/4_chat.py")

        if action_col2.button("Files", key=f"files-{repo['repo_name']}", use_container_width=True):
            st.session_state["selected_repo"] = repo["repo_name"]
            st.switch_page("pages/3_files.py")

        utility_col1, utility_col2 = st.columns(2)
        if utility_col1.button("Analyze", key=f"analyze-{repo['repo_name']}", use_container_width=True):
            st.session_state["selected_repo"] = repo["repo_name"]
            st.switch_page("pages/7_architecture.py")

        if utility_col2.button("Delete", key=f"delete-{repo['repo_name']}", use_container_width=True):
            try:
                api_client.delete_repo(backend_url(), repo["repo_name"])
                st.success(f"Deleted {repo['repo_name']}")
                st.rerun()
            except api_client.APIError as error:
                show_api_error(error)
