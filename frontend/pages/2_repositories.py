import streamlit as st

import api_client
from ui_helpers import backend_url, show_api_error


st.title("Repositories")

try:
    repos_payload = api_client.list_repos(backend_url())
except api_client.APIError as error:
    show_api_error(error)
    st.stop()

repos = repos_payload.get("repos", [])

if not repos:
    st.info("No repositories imported yet.")
    st.stop()

st.metric("Indexed repositories", repos_payload.get("total_repos", len(repos)))

for repo in repos:
    with st.container(border=True):
        left, middle, right, actions = st.columns([3, 1, 1, 2])

        if left.button(repo["repo_name"], key=f"open-{repo['repo_name']}"):
            st.session_state["selected_repo"] = repo["repo_name"]
            st.switch_page("pages/4_chat.py")

        middle.metric("Files", repo.get("total_files", 0))
        right.metric("Chunks", repo.get("total_chunks", 0))

        indexed_date = repo.get("indexed_date") or "not indexed"
        actions.caption(f"Indexed: {indexed_date}")

        if repo.get("readme_available"):
            actions.success("README available")

        if repo.get("setup_guide_available"):
            actions.success("Setup guide available")

        bug_count = repo.get("bug_count", 0)
        critical_bug_count = repo.get("critical_bug_count", 0)

        if critical_bug_count:
            actions.error(f"{critical_bug_count} critical bug(s)")
        elif bug_count:
            actions.warning(f"{bug_count} bug(s) detected")

        vulnerability_count = repo.get("vulnerability_count", 0)
        critical_vulnerability_count = repo.get("critical_vulnerability_count", 0)
        risk_score = repo.get("risk_score", 0)

        if critical_vulnerability_count:
            actions.error(
                f"{critical_vulnerability_count} critical security finding(s)"
            )
        elif vulnerability_count:
            actions.warning(
                f"{vulnerability_count} security finding(s) · risk {risk_score}/100"
            )

        if actions.button("Delete", key=f"delete-{repo['repo_name']}"):
            try:
                api_client.delete_repo(backend_url(), repo["repo_name"])
                st.success(f"Deleted {repo['repo_name']}")
                st.rerun()
            except api_client.APIError as error:
                show_api_error(error)
