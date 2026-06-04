import html

from theme_config import LANG_COLORS, THEME


def get_global_css() -> str:
    t = THEME

    return f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&display=swap');
@import url('https://fonts.googleapis.com/icon?family=Material+Icons');
@import url('https://fonts.googleapis.com/css2?family=Material+Symbols+Outlined');

*, *::before, *::after {{ box-sizing: border-box; }}

:root {{
    --cia-bg: {t['bg']};
    --cia-surface: {t['surface']};
    --cia-surface-elevated: {t['surface_elevated']};
    --cia-border: {t['border']};
    --cia-border-light: {t['border_light']};
    --cia-primary: {t['primary']};
    --cia-primary-hover: {t['primary_hover']};
    --cia-accent: {t['accent']};
    --cia-success: {t['success']};
    --cia-warning: {t['warning']};
    --cia-danger: {t['danger']};
    --cia-info: {t['info']};
    --cia-text: {t['text']};
    --cia-text-secondary: {t['text_secondary']};
    --cia-text-muted: {t['text_muted']};
}}

html, body, .stApp {{
    background-color: var(--cia-bg) !important;
    color: var(--cia-text) !important;
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif !important;
}}

#MainMenu, footer, header, .stDeployButton {{
    visibility: hidden !important;
    display: none !important;
}}

/* Fix sidebar collapse button icon without hiding the sidebar. */
[data-testid="stSidebarCollapseButton"] svg {{
    display: none !important;
}}

[data-testid="stSidebarCollapseButton"] span {{
    font-size: 0 !important;
    visibility: hidden !important;
}}

[data-testid="stAppViewContainer"] {{
    background:
        radial-gradient(circle at 18% 10%, {t['primary_glow']} 0, transparent 27%),
        radial-gradient(circle at 80% 2%, {t['accent_glow']} 0, transparent 24%),
        var(--cia-bg) !important;
}}

.block-container {{
    background: transparent !important;
    max-width: 1200px !important;
    padding: 2rem 2.5rem 3rem !important;
}}

[data-testid="stSidebar"] {{
    background: var(--cia-surface) !important;
    border-right: 1px solid var(--cia-border) !important;
}}

[data-testid="stSidebar"] * {{
    color: var(--cia-text) !important;
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif !important;
}}

h1, h2, h3, h4, h5, h6, p, label, span, div {{
    letter-spacing: 0 !important;
}}

h1, h2, h3, h4, h5, h6 {{
    color: var(--cia-text) !important;
}}

a {{
    color: var(--cia-primary) !important;
}}

.stButton > button,
.stDownloadButton > button {{
    background: {t['gradient_primary']} !important;
    border: none !important;
    border-radius: 8px !important;
    box-shadow: 0 0 20px {t['primary_glow']} !important;
    color: white !important;
    font-size: 14px !important;
    font-weight: 600 !important;
    letter-spacing: 0 !important;
    padding: 10px 20px !important;
    transition: all 0.2s ease !important;
}}

.stButton > button:hover,
.stDownloadButton > button:hover {{
    box-shadow: 0 4px 24px {t['primary_glow']} !important;
    filter: brightness(1.1) !important;
    transform: translateY(-1px) !important;
}}

.stButton > button:active,
.stDownloadButton > button:active {{
    transform: translateY(0) !important;
}}

.stTextInput > div > div > input,
.stTextArea textarea {{
    background: var(--cia-surface-elevated) !important;
    border: 1px solid var(--cia-border) !important;
    border-radius: 8px !important;
    color: var(--cia-text) !important;
    font-size: 14px !important;
    padding: 12px 16px !important;
    transition: border-color 0.2s ease, box-shadow 0.2s ease !important;
}}

.stTextInput > div > div > input:focus,
.stTextArea textarea:focus {{
    border-color: var(--cia-primary) !important;
    box-shadow: 0 0 0 3px {t['primary_glow_sm']} !important;
    outline: none !important;
}}

.stSelectbox > div > div,
[data-baseweb="select"] > div {{
    background: var(--cia-surface-elevated) !important;
    border-color: var(--cia-border) !important;
    color: var(--cia-text) !important;
}}

.stSlider > div > div > div > div {{
    background: var(--cia-primary) !important;
}}

[data-testid="metric-container"],
[data-testid="stMetric"] {{
    background: var(--cia-surface) !important;
    border: 1px solid var(--cia-border) !important;
    border-radius: 12px !important;
    padding: 20px !important;
}}

[data-testid="stMetricLabel"],
[data-testid="stMetricDelta"] {{
    color: var(--cia-text-secondary) !important;
}}

[data-testid="stMetricValue"] {{
    color: var(--cia-text) !important;
}}

[data-testid="stExpander"] {{
    background: var(--cia-surface) !important;
    border: 1px solid var(--cia-border) !important;
    border-radius: 10px !important;
    overflow: hidden !important;
}}

[data-testid="stExpander"] summary {{
    color: var(--cia-text) !important;
    font-weight: 500 !important;
    padding: 14px 16px !important;
}}

.stTabs [data-baseweb="tab-list"] {{
    background: var(--cia-surface) !important;
    border: 1px solid var(--cia-border) !important;
    border-radius: 10px !important;
    gap: 2px !important;
    padding: 4px !important;
}}

.stTabs [data-baseweb="tab"] {{
    background: transparent !important;
    border-radius: 8px !important;
    color: var(--cia-text-secondary) !important;
    font-weight: 500 !important;
    transition: all 0.2s ease !important;
}}

.stTabs [aria-selected="true"] {{
    background: {t['primary_glow']} !important;
    color: var(--cia-primary) !important;
}}

hr {{
    border: none !important;
    border-top: 1px solid var(--cia-border) !important;
    margin: 24px 0 !important;
}}

code {{
    background: var(--cia-surface-elevated) !important;
    border-radius: 4px !important;
    color: var(--cia-primary) !important;
    font-size: 13px !important;
    padding: 2px 6px !important;
}}

pre {{
    background: var(--cia-surface-elevated) !important;
    border: 1px solid var(--cia-border) !important;
    border-radius: 10px !important;
    padding: 16px !important;
}}

div[data-testid="stVerticalBlockBorderWrapper"] {{
    background: var(--cia-surface) !important;
    border-color: var(--cia-border) !important;
    border-radius: 12px !important;
}}

::-webkit-scrollbar {{ height: 6px; width: 6px; }}
::-webkit-scrollbar-track {{ background: var(--cia-bg); }}
::-webkit-scrollbar-thumb {{
    background: var(--cia-border);
    border-radius: 3px;
}}
::-webkit-scrollbar-thumb:hover {{ background: var(--cia-text-muted); }}

.muted {{
    color: var(--cia-text-secondary);
    font-size: 0.92rem;
}}

.language-badge,
.cia-badge {{
    align-items: center;
    border-radius: 999px;
    display: inline-flex;
    font-size: 11px;
    font-weight: 700;
    gap: 4px;
    letter-spacing: 0;
    margin: 0 0 0.25rem 0;
    padding: 3px 10px;
    text-transform: uppercase;
}}

.cia-card {{
    background: var(--cia-surface);
    border: 1px solid var(--cia-border);
    border-radius: 14px;
    padding: 20px;
    transition: all 0.25s ease;
}}

.cia-card:hover {{
    border-color: var(--cia-primary);
    box-shadow: 0 8px 30px {t['primary_glow']};
    transform: translateY(-3px);
}}

.cia-stat-grid {{
    display: grid;
    gap: 16px;
    grid-template-columns: repeat(auto-fit, minmax(160px, 1fr));
    margin: 16px 0;
}}

.cia-stat-card {{
    background: var(--cia-surface);
    border: 1px solid var(--cia-border);
    border-radius: 12px;
    padding: 20px;
    transition: all 0.2s ease;
}}

.cia-stat-label {{
    color: var(--cia-text-muted);
    font-size: 11px;
    font-weight: 600;
    letter-spacing: 0;
    text-transform: uppercase;
}}

.cia-stat-value {{
    color: var(--cia-text);
    font-size: 26px;
    font-weight: 700;
    margin-bottom: 4px;
    overflow-wrap: anywhere;
}}

.cia-progress {{
    background: var(--cia-surface-elevated);
    border-radius: 999px;
    height: 7px;
    overflow: hidden;
}}

.cia-progress > span {{
    background: var(--cia-gradient, {t['gradient_primary']});
    border-radius: 999px;
    display: block;
    height: 100%;
}}

.cia-message-row {{
    display: flex;
    margin: 8px 0;
}}

.cia-message-row.user {{
    justify-content: flex-end;
}}

.cia-message-row.assistant {{
    justify-content: flex-start;
}}

.cia-message {{
    border-radius: 18px;
    font-size: 14px;
    line-height: 1.65;
    max-width: 80%;
    padding: 12px 16px;
}}

.cia-message.user {{
    background: {t['gradient_primary']};
    border-radius: 18px 4px 18px 18px;
    box-shadow: 0 4px 16px {t['primary_glow']};
    color: white;
}}

.cia-message.assistant {{
    background: var(--cia-surface);
    border: 1px solid var(--cia-border);
    border-radius: 4px 18px 18px 18px;
    color: var(--cia-text);
}}

.cia-code-shell {{
    background: var(--cia-surface-elevated);
    border: 1px solid var(--cia-border);
    border-radius: 10px;
    overflow: hidden;
}}

.cia-code-header {{
    align-items: center;
    background: var(--cia-surface);
    border-bottom: 1px solid var(--cia-border);
    color: var(--cia-text-secondary);
    display: flex;
    font-size: 12px;
    justify-content: space-between;
    padding: 12px 16px;
}}

.cia-code-shell pre {{
    background: transparent !important;
    border: none !important;
    color: var(--cia-text-secondary);
    font-family: 'JetBrains Mono', 'Fira Code', monospace;
    font-size: 12px;
    line-height: 1.6;
    margin: 0;
    overflow-x: auto;
    white-space: pre-wrap;
    word-break: break-word;
}}

.cia-flow {{
    display: grid;
    gap: 12px;
    grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
    margin: 16px 0;
}}

.cia-flow-node {{
    background: var(--cia-surface);
    border: 1px solid var(--cia-border);
    border-radius: 12px;
    padding: 18px;
    text-align: center;
    transition: all 0.2s ease;
}}

.cia-flow-node:hover {{
    border-color: var(--cia-primary);
    box-shadow: 0 0 24px {t['primary_glow']};
    transform: translateY(-2px);
}}

.cia-flow-node strong {{
    color: var(--cia-text);
    display: block;
    margin-bottom: 4px;
}}

.cia-flow-node span {{
    color: var(--cia-text-secondary);
    font-size: 13px;
}}

@keyframes fadeInUp {{
    from {{ opacity: 0; transform: translateY(12px); }}
    to {{ opacity: 1; transform: translateY(0); }}
}}

@keyframes glow-pulse {{
    0%, 100% {{ box-shadow: 0 0 20px {t['primary_glow']}; }}
    50% {{ box-shadow: 0 0 40px {t['accent_glow']}; }}
}}

@keyframes shimmer {{
    0% {{ background-position: -200% center; }}
    100% {{ background-position: 200% center; }}
}}

.fade-in {{
    animation: fadeInUp 0.4s ease forwards;
}}

.cia-depth {{
    transform-style: preserve-3d;
}}

.cia-floating {{
    animation: fadeInUp 0.5s ease forwards, glow-pulse 3.8s ease-in-out infinite;
}}

@media (max-width: 760px) {{
    .block-container {{
        padding: 1.25rem !important;
    }}

    .cia-message {{
        max-width: 96%;
    }}
}}
</style>
"""


def page_header(title: str, subtitle: str = "", icon: str = "") -> str:
    t = THEME
    safe_title = html.escape(title)
    safe_subtitle = html.escape(subtitle)
    safe_icon = html.escape(icon)

    return f"""
<div class="fade-in" style="margin-bottom:32px;">
    <div style="display:flex;align-items:center;gap:14px;margin-bottom:6px;">
        <span style="font-size:32px;">{safe_icon}</span>
        <h1 style="
            color:{t['text']};
            font-size:28px;
            font-weight:700;
            letter-spacing:0;
            margin:0;
        ">{safe_title}</h1>
    </div>
    <p style="
        color:{t['text_secondary']};
        font-size:15px;
        line-height:1.6;
        margin:0;
        padding-left:46px;
    ">{safe_subtitle}</p>
    <div style="
        background:linear-gradient(90deg, {t['primary']} 0%, transparent 60%);
        height:1px;
        margin-top:16px;
    "></div>
</div>
"""


def stat_card(label: str, value: str, icon: str, color: str | None = None) -> str:
    t = THEME
    c = color or t["primary"]
    glow = _hex_to_rgba(c, 0.12)

    return f"""
<div class="cia-stat-card"
     onmouseover="this.style.borderColor='{c}';this.style.boxShadow='0 0 20px {glow}'"
     onmouseout="this.style.borderColor='{t['border']}';this.style.boxShadow='none'">
    <div style="font-size:22px;margin-bottom:8px;">{html.escape(icon)}</div>
    <div class="cia-stat-value" style="color:{c};">{html.escape(str(value))}</div>
    <div class="cia-stat-label">{html.escape(label)}</div>
</div>
"""


def badge(text: str, color: str) -> str:
    color_rgba = _hex_to_rgba(color, 0.15)
    border_rgba = _hex_to_rgba(color, 0.3)

    return f"""<span class="cia-badge" style="
        background:{color_rgba};
        border:1px solid {border_rgba};
        color:{color};
    ">{html.escape(text)}</span>"""


def repo_card(name: str, files: int, chunks: int, color: str = "#6366F1") -> str:
    t = THEME
    glow = _hex_to_rgba(color, 0.10)

    return f"""
<div style="
    background:{t['surface']};
    border:1px solid {t['border']};
    border-radius:14px;
    cursor:pointer;
    overflow:hidden;
    transition:all 0.25s ease;
" onmouseover="this.style.borderColor='{color}';this.style.transform='translateY(-3px)';this.style.boxShadow='0 8px 30px {glow}'"
  onmouseout="this.style.borderColor='{t['border']}';this.style.transform='translateY(0)';this.style.boxShadow='none'">
    <div style="height:4px;background:linear-gradient(90deg, {color}, {t['accent']});"></div>
    <div style="padding:20px;">
        <div style="
            color:{t['text']};
            font-size:18px;
            font-weight:700;
            margin-bottom:12px;
            overflow:hidden;
            text-overflow:ellipsis;
            white-space:nowrap;
        ">📁 {html.escape(name)}</div>
        <div style="display:flex;gap:16px;margin-bottom:16px;">
            <div>
                <div style="color:{color};font-size:20px;font-weight:700;">{files}</div>
                <div class="cia-stat-label">Files</div>
            </div>
            <div style="background:{t['border']};width:1px;"></div>
            <div>
                <div style="color:{t['accent']};font-size:20px;font-weight:700;">{chunks}</div>
                <div class="cia-stat-label">Chunks</div>
            </div>
        </div>
    </div>
</div>
"""


def source_card(
    file_path: str,
    start_line: int,
    end_line: int,
    language: str,
    similarity: float,
    content: str,
) -> str:
    t = THEME
    lang_color = LANG_COLORS.get(language, LANG_COLORS["default"])
    score_pct = int(similarity * 100)
    score_color = t["success"] if score_pct >= 70 else t["warning"] if score_pct >= 40 else t["text_secondary"]
    preview = html.escape(content[:300])

    return f"""
<div style="
    background:{t['surface']};
    border:1px solid {t['border']};
    border-radius:12px;
    margin-bottom:12px;
    overflow:hidden;
    transition:border-color 0.2s ease;
" onmouseover="this.style.borderColor='{lang_color}'"
  onmouseout="this.style.borderColor='{t['border']}'">
    <div style="
        align-items:center;
        background:{t['surface_elevated']};
        border-bottom:1px solid {t['border']};
        display:flex;
        flex-wrap:wrap;
        gap:8px;
        justify-content:space-between;
        padding:12px 16px;
    ">
        <span style="
            color:{t['text']};
            font-family:monospace;
            font-size:13px;
            font-weight:500;
        ">📄 {html.escape(file_path)}</span>
        <div style="align-items:center;display:flex;gap:8px;">
            {badge(language, lang_color)}
            <span style="color:{t['text_muted']};font-size:12px;">L{start_line}-{end_line}</span>
            <span style="color:{score_color};font-size:12px;font-weight:600;">{score_pct}% match</span>
        </div>
    </div>
    <pre style="
        background:transparent !important;
        border:none !important;
        color:{t['text_secondary']};
        font-family:'JetBrains Mono','Fira Code',monospace;
        font-size:12px;
        line-height:1.6;
        margin:0;
        overflow-x:auto;
        padding:14px 16px;
        white-space:pre-wrap;
        word-break:break-word;
    ">{preview}{'...' if len(content) > 300 else ''}</pre>
</div>
"""


def chat_bubble_user(message: str) -> str:
    safe_message = html.escape(message).replace("\n", "<br>")

    return f"""
<div class="cia-message-row user">
    <div class="cia-message user">{safe_message}</div>
</div>
"""


def chat_bubble_ai(message: str, chunks_used: int = 0, model: str = "") -> str:
    t = THEME
    safe_message = html.escape(message).replace("\n", "<br>")
    safe_model = html.escape(model)
    meta = (
        f'<div style="color:{t["text_muted"]};font-size:11px;margin-top:8px;">'
        f'Used {chunks_used} sources'
        f"{' · ' + safe_model if safe_model else ''}</div>"
        if chunks_used or model
        else ""
    )

    return f"""
<div style="display:flex;gap:12px;justify-content:flex-start;margin:8px 0;">
    <div style="
        align-items:center;
        background:{t['gradient_primary']};
        border-radius:8px;
        display:flex;
        font-size:16px;
        height:32px;
        justify-content:center;
        min-width:32px;
        width:32px;
    ">🔍</div>
    <div class="cia-message assistant">{safe_message}{meta}</div>
</div>
"""


def _hex_to_rgba(color: str, alpha: float) -> str:
    if not color.startswith("#") or len(color) != 7:
        return f"rgba(99, 102, 241, {alpha})"

    red = int(color[1:3], 16)
    green = int(color[3:5], 16)
    blue = int(color[5:7], 16)
    return f"rgba({red}, {green}, {blue}, {alpha})"
