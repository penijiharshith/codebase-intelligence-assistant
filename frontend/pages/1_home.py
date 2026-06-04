import streamlit as st

import api_client
from components.cards import render_card, render_stat_card
from custom_styles import get_global_css, page_header
from ui_helpers import backend_url, show_api_error


st.markdown(get_global_css(), unsafe_allow_html=True)
st.markdown(
    f"""
    <div class="fade-in" style="
        background:linear-gradient(135deg, #6366F1 0%, #8B5CF6 100%);
        border-radius:16px;
        margin-bottom:32px;
        overflow:hidden;
        padding:48px 40px;
        position:relative;
    ">
        <div style="
            background:rgba(255,255,255,0.05);
            border-radius:50%;
            height:200px;
            position:absolute;
            right:-50px;
            top:-50px;
            width:200px;
        "></div>
        <h1 style="
            color:white;
            font-size:40px;
            font-weight:800;
            letter-spacing:0;
            margin:0 0 12px;
            position:relative;
        ">Codebase Intelligence</h1>
        <p style="
            color:rgba(255,255,255,0.82);
            font-size:18px;
            line-height:1.6;
            margin:0;
            max-width:560px;
            position:relative;
        ">Understand any GitHub repository instantly. Ask questions, search semantically, and get answers with exact file citations.</p>
    </div>
    """,
    unsafe_allow_html=True,
)
st.markdown(
    page_header("Import Repository", "Paste a public GitHub URL to get started.", "📥"),
    unsafe_allow_html=True,
)

intro_col, signal_col = st.columns([2, 1])

with intro_col:
    with st.container(border=True):
        repo_url = st.text_input(
            "GitHub repository URL",
            placeholder="https://github.com/user/repo.git",
        )
        import_clicked = st.button(
            "Import Repository",
            type="primary",
            use_container_width=True,
        )

with signal_col:
    render_card(
        title="Ready for analysis",
        content="Clone a GitHub repository, read supported source files, create chunks, and store embeddings for search and chat.",
        icon="AI",
        variant="highlight",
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
    st.markdown("### Latest import")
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
