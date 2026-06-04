import streamlit as st

from theme_config import DARK_THEME, LIGHT_THEME, RADIUS, SHADOWS, TYPOGRAPHY


def get_active_theme_name() -> str:
    return st.session_state.get("theme", "light")


def current_theme() -> dict:
    return LIGHT_THEME if get_active_theme_name() == "light" else DARK_THEME


def get_theme_css(theme_name: str) -> str:
    theme = LIGHT_THEME if theme_name == "light" else DARK_THEME

    return f"""
    <style>
    :root {{
        --cia-primary: {theme["primary"]};
        --cia-secondary: {theme["secondary"]};
        --cia-accent: {theme["accent"]};
        --cia-success: {theme["success"]};
        --cia-warning: {theme["warning"]};
        --cia-danger: {theme["danger"]};
        --cia-bg: {theme["background"]};
        --cia-surface: {theme["surface"]};
        --cia-surface-2: {theme["surface_secondary"]};
        --cia-border: {theme["border"]};
        --cia-text: {theme["text_primary"]};
        --cia-text-2: {theme["text_secondary"]};
        --cia-text-3: {theme["text_tertiary"]};
        --cia-shadow-light: {theme["shadow_light"]};
        --cia-shadow-medium: {theme["shadow_medium"]};
        --cia-shadow-heavy: {theme["shadow_heavy"]};
        --cia-font: {TYPOGRAPHY["font_family"]};
        --cia-radius-sm: {RADIUS["sm"]}px;
        --cia-radius-md: {RADIUS["md"]}px;
        --cia-radius-lg: {RADIUS["lg"]}px;
        --cia-radius-xl: {RADIUS["xl"]}px;
    }}

    html, body, .stApp {{
        background: var(--cia-bg);
        color: var(--cia-text);
        font-family: var(--cia-font);
    }}

    .stApp {{
        transition: background 180ms ease, color 180ms ease;
    }}

    [data-testid="stAppViewContainer"] {{
        background:
            linear-gradient(135deg, rgba(0, 102, 204, 0.045), transparent 34%),
            linear-gradient(225deg, rgba(124, 58, 237, 0.045), transparent 34%),
            var(--cia-bg);
    }}

    [data-testid="stSidebar"] {{
        background: linear-gradient(180deg, var(--cia-surface) 0%, var(--cia-surface-2) 100%);
        border-right: 1px solid var(--cia-border);
    }}

    [data-testid="stSidebar"] * {{
        font-family: var(--cia-font);
    }}

    .main .block-container {{
        max-width: 1240px;
        padding-top: 1.8rem;
        padding-bottom: 3rem;
    }}

    h1, h2, h3, h4, h5, h6 {{
        color: var(--cia-text);
        letter-spacing: 0;
    }}

    p, span, label, div {{
        letter-spacing: 0;
    }}

    a {{
        color: var(--cia-primary);
    }}

    [data-testid="stMetric"] {{
        background: var(--cia-surface);
        border: 1px solid var(--cia-border);
        border-radius: var(--cia-radius-md);
        padding: 0.85rem 1rem;
        box-shadow: {SHADOWS["sm"]};
    }}

    [data-testid="stMetricLabel"] {{
        color: var(--cia-text-3);
    }}

    [data-testid="stMetricValue"] {{
        color: var(--cia-text);
    }}

    .stButton > button,
    .stDownloadButton > button {{
        border-radius: var(--cia-radius-md);
        border: 1px solid var(--cia-border);
        font-weight: 650;
        transition: transform 140ms ease, box-shadow 140ms ease, border-color 140ms ease;
    }}

    .stButton > button:hover,
    .stDownloadButton > button:hover {{
        transform: translateY(-1px);
        box-shadow: {SHADOWS["md"]};
        border-color: var(--cia-primary);
    }}

    [data-testid="stTextInput"] input,
    [data-testid="stTextArea"] textarea,
    [data-testid="stSelectbox"] div,
    [data-testid="stSlider"] {{
        border-color: var(--cia-border);
    }}

    div[data-testid="stVerticalBlockBorderWrapper"] {{
        border-color: var(--cia-border);
        box-shadow: {SHADOWS["sm"]};
        border-radius: var(--cia-radius-md);
    }}

    .language-badge,
    .cia-badge {{
        border-radius: 999px;
        color: var(--cia-text);
        display: inline-block;
        font-size: 0.78rem;
        font-weight: 700;
        margin: 0 0 0.25rem 0;
        padding: 0.18rem 0.52rem;
    }}

    .muted {{
        color: var(--cia-text-2);
        font-size: 0.92rem;
    }}

    .cia-page-shell {{
        animation: cia-fade-up 360ms ease both;
    }}

    .cia-hero {{
        background:
            linear-gradient(135deg, var(--cia-primary) 0%, var(--cia-accent) 100%);
        border-radius: var(--cia-radius-lg);
        color: white;
        padding: clamp(1.1rem, 2.6vw, 2rem);
        box-shadow: {SHADOWS["lg"]};
        transform: perspective(1200px) rotateX(0deg);
    }}

    .cia-hero h1 {{
        color: white;
        font-size: clamp(2rem, 4vw, 3rem);
        margin: 0 0 0.45rem 0;
    }}

    .cia-hero p {{
        color: rgba(255, 255, 255, 0.88);
        margin: 0;
        max-width: 820px;
    }}

    .cia-header-grid {{
        align-items: center;
        display: grid;
        gap: 1rem;
        grid-template-columns: minmax(0, 1fr) auto auto;
    }}

    .cia-card {{
        background: var(--cia-surface);
        border: 1px solid var(--cia-border);
        border-radius: var(--cia-radius-md);
        box-shadow: {SHADOWS["sm"]};
        padding: 1.05rem;
        transition: transform 180ms ease, box-shadow 180ms ease, border-color 180ms ease;
    }}

    .cia-card:hover {{
        border-color: color-mix(in srgb, var(--cia-primary) 54%, var(--cia-border));
        box-shadow: {SHADOWS["lg"]};
        transform: translateY(-2px);
    }}

    .cia-glass {{
        background: {theme["glass"]};
        border: 1px solid {theme["glass_border"]};
        border-radius: var(--cia-radius-md);
        backdrop-filter: blur(14px);
        box-shadow: {SHADOWS["md"]};
    }}

    .cia-stat-grid {{
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
        gap: 0.85rem;
        margin: 1rem 0;
    }}

    .cia-stat-card {{
        background: var(--cia-surface);
        border: 1px solid var(--cia-border);
        border-radius: var(--cia-radius-md);
        padding: 1rem;
        box-shadow: {SHADOWS["sm"]};
    }}

    .cia-stat-label {{
        color: var(--cia-text-3);
        font-size: 0.78rem;
        font-weight: 700;
        text-transform: uppercase;
    }}

    .cia-stat-value {{
        color: var(--cia-text);
        font-size: 1.7rem;
        font-weight: 780;
        margin-top: 0.2rem;
        overflow-wrap: anywhere;
    }}

    .cia-progress {{
        background: var(--cia-surface-2);
        border-radius: 999px;
        height: 0.55rem;
        overflow: hidden;
    }}

    .cia-progress > span {{
        background: linear-gradient(90deg, var(--cia-primary), var(--cia-accent));
        display: block;
        height: 100%;
        border-radius: 999px;
    }}

    .cia-depth {{
        transform-style: preserve-3d;
        transition: transform 220ms ease, box-shadow 220ms ease;
    }}

    .cia-depth:hover {{
        box-shadow: {SHADOWS["xl"]};
        transform: perspective(900px) rotateX(1deg) rotateY(-1deg) translateY(-2px);
    }}

    .cia-message-row {{
        display: flex;
        margin: 0.75rem 0;
    }}

    .cia-message-row.user {{
        justify-content: flex-end;
    }}

    .cia-message-row.assistant {{
        justify-content: flex-start;
    }}

    .cia-message {{
        border: 1px solid var(--cia-border);
        border-radius: var(--cia-radius-md);
        box-shadow: {SHADOWS["sm"]};
        line-height: 1.55;
        max-width: min(760px, 82%);
        padding: 0.85rem 1rem;
    }}

    .cia-message.user {{
        background: var(--cia-primary);
        border-color: var(--cia-primary);
        color: white;
    }}

    .cia-message.assistant {{
        background: var(--cia-surface);
        color: var(--cia-text);
    }}

    .cia-code-shell {{
        background: #20242C;
        border: 1px solid #3A4250;
        border-radius: var(--cia-radius-md);
        overflow: hidden;
    }}

    .cia-code-header {{
        align-items: center;
        background: #171B22;
        color: #CBD5E1;
        display: flex;
        font-size: 0.8rem;
        justify-content: space-between;
        padding: 0.7rem 0.9rem;
    }}

    .cia-code-shell pre {{
        color: #E5E7EB;
        margin: 0;
        overflow-x: auto;
        padding: 1rem;
        white-space: pre-wrap;
    }}

    .cia-flow {{
        display: grid;
        gap: 0.75rem;
        grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
        margin: 1rem 0;
    }}

    .cia-flow-node {{
        background: var(--cia-surface);
        border: 1px solid var(--cia-border);
        border-radius: var(--cia-radius-md);
        padding: 1rem;
        position: relative;
        text-align: center;
    }}

    .cia-flow-node strong {{
        color: var(--cia-text);
        display: block;
        margin-bottom: 0.2rem;
    }}

    .cia-flow-node span {{
        color: var(--cia-text-2);
        font-size: 0.88rem;
    }}

    @keyframes cia-fade-up {{
        from {{ opacity: 0; transform: translateY(8px); }}
        to {{ opacity: 1; transform: translateY(0); }}
    }}

    @keyframes cia-float {{
        0%, 100% {{ transform: translateY(0); }}
        50% {{ transform: translateY(-6px); }}
    }}

    @keyframes cia-pulse {{
        0%, 100% {{ opacity: 1; }}
        50% {{ opacity: 0.48; }}
    }}

    .cia-floating {{
        animation: cia-float 4s ease-in-out infinite;
    }}

    .cia-pulse {{
        animation: cia-pulse 1.8s ease-in-out infinite;
    }}

    @media (max-width: 760px) {{
        .main .block-container {{
            padding-left: 1rem;
            padding-right: 1rem;
        }}

        .cia-message {{
            max-width: 96%;
        }}

        .cia-header-grid {{
            grid-template-columns: minmax(0, 1fr);
        }}
    }}
    </style>
    """
