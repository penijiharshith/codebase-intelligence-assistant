from components.cards import render_stat_card


def render_animated_counter(label: str, value: int, suffix: str = "", icon: str = "") -> None:
    render_stat_card(label=label, value=f"{value}{suffix}", icon=icon)
