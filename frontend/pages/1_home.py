import streamlit as st

import api_client
from components.cards import render_stat_card
from custom_styles import get_global_css, page_header
from ui_helpers import backend_url, show_api_error


st.markdown(get_global_css(), unsafe_allow_html=True)
st.markdown(
    page_header("Dashboard Home & Repo Import", "Analyze your codebase with AI.", "⌘"),
    unsafe_allow_html=True,
)

with st.container(border=True):
    st.markdown(
        """
        <div class="stitch-kicker">Import Repository</div>
        <div style="color:#F8FAFC;font-size:15px;font-weight:700;margin:2px 0 10px;">
            Connect a GitHub repository and build the searchable code graph.
        </div>
        """,
        unsafe_allow_html=True,
    )
    input_col, button_col = st.columns([4, 1.35])
    with input_col:
        repo_url = st.text_input(
            "GitHub repository URL",
            placeholder="Enter GitHub URL, e.g. https://github.com/user/repo",
        )
    with button_col:
        st.write("")
        import_clicked = st.button(
            "Import Repository",
            type="primary",
            use_container_width=True,
        )
    st.markdown(
        """
        <div class="stitch-hero-stage">
            <div class="stitch-pipeline">
                <div class="stitch-pipeline-node">
                    <div class="stitch-pipeline-icon">GH</div>
                    <div style="color:#F8FAFC;font-weight:700;">GitHub Node</div>
                    <div class="stitch-mini-label">Connected, fetching...</div>
                </div>
                <div class="stitch-pipeline-node">
                    <div class="stitch-pipeline-icon">CH</div>
                    <div style="color:#F8FAFC;font-weight:700;">File Chunks</div>
                    <div class="stitch-mini-label">Processing code files</div>
                </div>
                <div class="stitch-pipeline-node">
                    <div class="stitch-pipeline-icon">VE</div>
                    <div style="color:#F8FAFC;font-weight:700;">Vector Embeddings</div>
                    <div class="stitch-mini-label">Indexing semantic memory</div>
                </div>
                <div class="stitch-pipeline-node">
                    <div class="stitch-pipeline-icon">AI</div>
                    <div style="color:#F8FAFC;font-weight:700;">Search/Chat</div>
                    <div class="stitch-mini-label">Ready for answers</div>
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

if import_clicked:
    if not repo_url.strip():
        st.error("Enter a GitHub repository URL.")
    else:
        try:
            with st.status("Importing repository", expanded=True) as status:
                import_result = api_client.import_repo(backend_url(), repo_url.strip())
                repo_name = import_result["repo_name"]
                st.write(f"Imported {repo_name}")

                status.update(label="Indexing code chunks", state="running")
                index_result = api_client.index_repo(backend_url(), repo_name)
                st.write(f"Stored {index_result['total_chunks']} searchable chunks")

                status.update(label="Repository ready", state="complete")

            st.session_state["selected_repo"] = repo_name
            st.session_state["last_import"] = {
                "repo_name": repo_name,
                "total_files": index_result["total_files"],
                "total_chunks": index_result["total_chunks"],
            }
        except api_client.APIError as error:
            show_api_error(error)

last_import = st.session_state.get("last_import")

if last_import:
    st.markdown("### Recent Activity")
    stat_col1, stat_col2, stat_col3 = st.columns(3)

    with stat_col1:
        render_stat_card("Repository", last_import["repo_name"], icon="Repo")
    with stat_col2:
        render_stat_card("Files", last_import["total_files"], icon="Files")
    with stat_col3:
        render_stat_card("Chunks", last_import["total_chunks"], icon="Chunks")

    action_col1, action_col2, action_col3 = st.columns(3)

    if action_col1.button("Open Chat", use_container_width=True):
        st.switch_page("pages/4_chat.py")

    if action_col2.button("Browse Files", use_container_width=True):
        st.switch_page("pages/3_files.py")

    if action_col3.button("Open Setup Guide", use_container_width=True):
        st.session_state["selected_repo"] = last_import["repo_name"]
        st.switch_page("pages/11_setup_guide.py")
else:
    st.markdown(
        """
        <div class="stitch-panel" style="margin-top:16px;">
            <div class="stitch-kicker">Recent Activity</div>
            <div style="display:grid;grid-template-columns:2fr 1fr 1fr;gap:12px;margin-top:12px;">
                <div class="muted">Repo</div>
                <div class="muted">Status</div>
                <div class="muted">Time</div>
                <div style="color:#A7B4C8;">No repository imported yet</div>
                <div style="color:#6B7A90;">Waiting</div>
                <div style="color:#6B7A90;">--</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
