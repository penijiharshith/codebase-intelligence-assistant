import html

import streamlit as st

from ui_helpers import copy_button
from theme_config import SEVERITY_COLORS, THEME


DIFFICULTY_COLORS = {
    "beginner": SEVERITY_COLORS["low"],
    "intermediate": SEVERITY_COLORS["medium"],
    "advanced": SEVERITY_COLORS["critical"],
}


def display_prerequisite(item: dict) -> None:
    """Render a setup prerequisite with optional install link."""
    name = item.get("name", "Tool")
    version = item.get("version", "")
    description = item.get("description", "")
    install_url = item.get("install_url", "")

    with st.container(border=True):
        title = f"**{name}**"

        if version:
            title = f"{title} `{version}`"

        st.markdown(title)

        if description:
            st.caption(description)

        if install_url:
            st.markdown(f"[Install {name}]({install_url})")


def display_setup_step(step: dict, step_number: int) -> None:
    """Render a numbered setup step and copyable command."""
    title = step.get("title", "Setup step")
    command = step.get("command", "")
    description = step.get("description", "")

    with st.container(border=True):
        st.markdown(f"**{step_number}. {title}**")

        if description:
            st.write(description)

        if command:
            st.code(command, language="bash")
            copy_button(
                "Copy Command",
                command,
                key=f"copy-setup-command-{step_number}-{hash(command)}",
            )


def display_env_variables_table(vars: list[dict]) -> None:
    """Display required environment variables in a readable table."""
    if not vars:
        st.info("No required environment variables were detected.")
        return

    rows = [
        {
            "Name": item.get("name", ""),
            "Example": item.get("example", ""),
            "Required": "yes" if item.get("required", True) else "no",
            "Description": item.get("description", ""),
        }
        for item in vars
    ]
    st.dataframe(rows, use_container_width=True, hide_index=True)


def display_checklist(steps: list[dict]) -> None:
    """Render an interactive checklist and progress tracker."""
    if not steps:
        st.info("No checklist items are available yet.")
        return

    state_key = "setup_checklist_state"

    if state_key not in st.session_state:
        st.session_state[state_key] = {}

    completed = 0

    for index, step in enumerate(steps, start=1):
        label = step.get("title") or step.get("check") or f"Step {index}"
        key = f"setup-check-{index}-{label}"
        checked = st.checkbox(label, key=key)
        st.session_state[state_key][key] = checked

        if checked:
            completed += 1

    progress = completed / len(steps)
    st.progress(progress, text=f"{completed}/{len(steps)} steps complete")


def display_troubleshooting(issues: list[dict]) -> None:
    """Render troubleshooting FAQs as expanders."""
    if not issues:
        st.info("No troubleshooting issues were generated.")
        return

    for issue in issues:
        problem = issue.get("problem", "Common issue")
        solution = issue.get("solution", "Review logs and configuration.")

        with st.expander(problem):
            st.write(solution)


def difficulty_badge(difficulty: str) -> str:
    """Return a compact difficulty badge."""
    normalized = (difficulty or "beginner").lower()
    color = DIFFICULTY_COLORS.get(normalized, DIFFICULTY_COLORS["beginner"])
    label = html.escape(normalized.title())

    return (
        f'<span class="cia-badge" style="background:{color}24;border:1px solid {color}55;'
        f'color:{color};border-radius:20px;'
        "display:inline-block;font-size:0.8rem;font-weight:700;"
        f'padding:0.18rem 0.5rem;">{label}</span>'
    )
