"""Clinical Executive Light design system for Med Targeting (Streamlit).

Single cohesive light theme paired natively with .streamlit/config.toml:
  - Primary (Medical Trust / Focus Lab): #0F4C81
  - Secondary (Clinical Availability / Positive): #00A896
  - Executive Accents (VIP / Alerts / Gap): #D97706 (Amber) & #E11D48 (Coral)
  - Competition / Neutral Market: #64748B (Slate) & #6366F1 (Indigo)
  - Canvas: #F8FAFC with subtle blueprint dot grid | Surface: #FFFFFF | Ink: #0F172A

All HTML helpers flatten leading indentation via _flat_html() so CommonMark
never converts HTML blocks into escaped <pre><code> snippets.
"""

from __future__ import annotations

import html
from typing import Any

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

PALETTE: dict[str, str] = {
    "primary": "#0F4C81",
    "primary_soft": "#E6F0F8",
    "secondary": "#00A896",
    "secondary_soft": "#E0F5F2",
    "amber": "#D97706",
    "amber_soft": "#FEF3C7",
    "coral": "#E11D48",
    "coral_soft": "#FFE4E6",
    "slate": "#64748B",
    "indigo": "#6366F1",
    "indigo_soft": "#EEF2FF",
    "bg": "#F8FAFC",
    "surface": "#FFFFFF",
    "surface_alt": "#F1F5F9",
    "border": "#CBD5E1",
    "border_strong": "#94A3B8",
    "grid": "#E2E8F0",
    "text": "#0F172A",
    "text_muted": "#475569",
    "axis_text": "#334155",
    "map_style": "carto-positron",
}

PLOTLY_CONFIG: dict[str, Any] = {
    "displayModeBar": True,
    "displaylogo": False,
    "responsive": True,
    "modeBarButtonsToRemove": ["lasso2d", "select2d"],
}

PLOTLY_MAP_CONFIG: dict[str, Any] = {
    "displayModeBar": True,
    "displaylogo": False,
    "responsive": True,
    "modeBarButtonsToRemove": ["lasso2d", "select2d"],
}


def _flat_html(raw: str) -> str:
    """Strip leading indentation from every line to guarantee zero Markdown code-block escaping."""
    return "\n".join(line.lstrip() for line in raw.splitlines() if line.strip())


def inject_clinical_theme_css() -> dict[str, str]:
    """Inject Clinical Executive Light CSS styling across layout, widgets, cards, and HTML tables."""
    p = PALETTE
    css = _flat_html(f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@500;700&family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');
:root {{
--ce-primary: {p['primary']};
--ce-primary-soft: {p['primary_soft']};
--ce-secondary: {p['secondary']};
--ce-secondary-soft: {p['secondary_soft']};
--ce-amber: {p['amber']};
--ce-amber-soft: {p['amber_soft']};
--ce-coral: {p['coral']};
--ce-coral-soft: {p['coral_soft']};
--ce-indigo: {p['indigo']};
--ce-indigo-soft: {p['indigo_soft']};
--ce-bg: {p['bg']};
--ce-surface: {p['surface']};
--ce-surface-alt: {p['surface_alt']};
--ce-border: {p['border']};
--ce-border-strong: {p['border_strong']};
--ce-text: {p['text']};
--ce-muted: {p['text_muted']};
}}
html, body, .stApp {{
font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif !important;
color: var(--ce-text) !important;
}}
.stApp {{
background-color: var(--ce-bg) !important;
background-image: radial-gradient(rgba(15, 76, 129, 0.08) 1px, transparent 1px);
background-size: 22px 22px;
}}
header[data-testid="stHeader"] {{
background-color: var(--ce-bg) !important;
border-bottom: 1.5px solid var(--ce-border) !important;
}}
.block-container {{
padding-top: 2.3rem !important;
padding-bottom: 2.2rem !important;
max-width: 1380px;
}}
section[data-testid="stSidebar"] {{
background-color: var(--ce-surface) !important;
border-right: 1.5px solid var(--ce-border) !important;
}}
section[data-testid="stSidebar"] .stMarkdown, section[data-testid="stSidebar"] label, section[data-testid="stSidebar"] span, section[data-testid="stSidebar"] p {{
color: var(--ce-text) !important;
}}
div[data-baseweb="select"] > div, div[data-baseweb="base-input"] > div {{
background-color: var(--ce-surface) !important;
border: 1.5px solid var(--ce-border) !important;
color: var(--ce-text) !important;
border-radius: 7px !important;
}}
div[data-baseweb="select"] span, div[data-baseweb="select"] input, ul[role="listbox"] li {{
color: var(--ce-text) !important;
background-color: var(--ce-surface) !important;
}}
div[data-testid="stWidgetLabel"] label, div[data-testid="stWidgetLabel"] p {{
color: var(--ce-text) !important;
font-weight: 600 !important;
font-size: 0.84rem !important;
}}
.stButton > button {{
background-color: var(--ce-primary) !important;
color: #FFFFFF !important;
border: 1.5px solid var(--ce-primary) !important;
border-radius: 7px !important;
font-weight: 700 !important;
}}
.stButton > button:hover {{
background-color: #0B3A63 !important;
border-color: #0B3A63 !important;
color: #FFFFFF !important;
}}
.ce-hero {{
background: var(--ce-surface);
border: 1.5px solid var(--ce-border);
border-top: 4px solid var(--ce-primary);
border-radius: 10px;
padding: 18px 22px;
box-shadow: 0 2px 6px rgba(15, 23, 42, 0.05);
margin-bottom: 16px;
}}
.ce-hero-title {{
font-size: 1.52rem;
font-weight: 800;
letter-spacing: -0.02em;
color: var(--ce-text);
margin: 0 0 6px 0;
line-height: 1.2;
}}
.ce-hero-sub {{
font-size: 0.93rem;
color: var(--ce-muted);
margin: 0;
line-height: 1.5;
}}
.ce-pill-row {{
margin-top: 10px;
display: flex;
flex-wrap: wrap;
gap: 6px;
}}
.tech-pill {{
display: inline-flex;
align-items: center;
font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
font-size: 0.74rem;
font-weight: 700;
letter-spacing: 0.01em;
padding: 4px 10px;
border-radius: 5px;
border: 1.5px solid var(--ce-primary);
background: var(--ce-primary-soft);
color: var(--ce-primary);
white-space: nowrap;
}}
.tech-pill.real {{ border-color: var(--ce-secondary); background: var(--ce-secondary-soft); color: #0F5E56; }}
.tech-pill.proj {{ border-color: var(--ce-indigo); background: var(--ce-indigo-soft); color: #3730A3; }}
.tech-pill.sim  {{ border-color: var(--ce-amber); background: var(--ce-amber-soft); color: #92400E; }}
.tech-pill.alert {{ border-color: var(--ce-coral); background: var(--ce-coral-soft); color: #9F1239; }}
.kpi-card {{
background: var(--ce-surface);
border: 1.5px solid var(--ce-border);
border-top: 4px solid var(--ce-primary);
border-radius: 9px;
padding: 13px 15px;
box-shadow: 0 1px 4px rgba(15, 23, 42, 0.04);
height: 100%;
margin-bottom: 10px;
}}
.kpi-card.real  {{ border-top-color: var(--ce-secondary); }}
.kpi-card.proj  {{ border-top-color: var(--ce-indigo); }}
.kpi-card.sim   {{ border-top-color: var(--ce-amber); }}
.kpi-card.alert {{ border-top-color: var(--ce-coral); }}
.kpi-label {{
font-size: 0.74rem;
text-transform: uppercase;
letter-spacing: 0.05em;
color: var(--ce-muted);
font-weight: 700;
margin-bottom: 5px;
}}
.kpi-value {{
font-size: 1.44rem;
font-weight: 800;
color: var(--ce-text);
font-variant-numeric: tabular-nums;
line-height: 1.15;
}}
.kpi-sub {{
font-size: 0.79rem;
color: var(--ce-muted);
margin-top: 5px;
line-height: 1.35;
}}
.ce-callout {{
background: var(--ce-surface);
border: 1.5px solid var(--ce-border);
border-left: 5px solid var(--ce-primary);
border-radius: 9px;
padding: 14px 18px;
margin: 10px 0 16px 0;
box-shadow: 0 1px 4px rgba(15, 23, 42, 0.04);
}}
.ce-callout.roi {{ border-left-color: var(--ce-secondary); background: linear-gradient(90deg, #F0FDFA 0%, #FFFFFF 35%); }}
.ce-callout.alert {{ border-left-color: var(--ce-coral); background: linear-gradient(90deg, #FFF1F2 0%, #FFFFFF 35%); }}
.ce-callout-title {{
font-size: 0.96rem;
font-weight: 800;
color: var(--ce-text);
margin-bottom: 5px;
}}
.ce-callout-body {{
font-size: 0.86rem;
color: var(--ce-muted);
line-height: 1.48;
font-variant-numeric: tabular-nums;
}}
.step-grid {{
display: grid;
grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
gap: 12px;
margin: 10px 0 18px 0;
}}
.step-card {{
background: var(--ce-surface);
border: 1.5px solid var(--ce-border);
border-top: 4px solid var(--ce-primary);
border-radius: 9px;
padding: 14px 15px;
box-shadow: 0 1px 4px rgba(15, 23, 42, 0.04);
}}
.step-card.real {{ border-top-color: var(--ce-secondary); }}
.step-card.proj {{ border-top-color: var(--ce-indigo); }}
.step-card.sim  {{ border-top-color: var(--ce-amber); }}
.step-num {{
font-family: 'JetBrains Mono', ui-monospace, monospace;
font-size: 0.72rem;
font-weight: 700;
color: var(--ce-primary);
text-transform: uppercase;
margin-bottom: 4px;
}}
.step-title {{
font-size: 0.96rem;
font-weight: 800;
color: var(--ce-text);
margin-bottom: 6px;
}}
.step-body {{
font-size: 0.83rem;
color: var(--ce-muted);
line-height: 1.44;
}}
.bp-table-wrap {{
width: 100%;
overflow-x: auto;
background: var(--ce-surface);
border: 1.5px solid var(--ce-border);
border-radius: 9px;
box-shadow: 0 1px 4px rgba(15, 23, 42, 0.04);
margin-top: 6px;
}}
table.bp-table {{
width: 100%;
border-collapse: collapse;
font-size: 0.81rem;
font-variant-numeric: tabular-nums;
}}
table.bp-table th {{
background: var(--ce-surface-alt);
color: var(--ce-text);
font-weight: 700;
padding: 8px 9px;
border-bottom: 1.5px solid var(--ce-border-strong);
text-align: center !important;
white-space: normal;
}}
table.bp-table td {{
padding: 7px 9px;
border-bottom: 1px solid #E2E8F0;
color: var(--ce-text);
text-align: center !important;
vertical-align: middle;
}}
table.bp-table tr:nth-child(even) td {{
background: #F8FAFC;
}}
.cell-truncate {{
display: inline-block;
cursor: help;
border-bottom: 1px dotted #94A3B8;
}}
.ce-guide-note {{
font-size: 0.79rem;
color: var(--ce-muted);
background: #F8FAFC;
border-left: 3px solid var(--ce-secondary);
padding: 6px 10px;
border-radius: 5px;
margin: 2px 0 8px 0;
line-height: 1.42;
}}
.bp-legend {{
background: var(--ce-surface-alt);
border: 1px solid var(--ce-border);
border-left: 4px solid var(--ce-primary);
border-radius: 7px;
padding: 9px 13px;
margin: 7px 0 16px 0;
font-size: 0.80rem;
color: var(--ce-muted);
line-height: 1.48;
}}
.bp-legend strong {{
color: var(--ce-text);
}}
.sidebar-brand {{
background: var(--ce-primary-soft);
border: 1.5px solid var(--ce-border);
border-left: 4px solid var(--ce-primary);
border-radius: 8px;
padding: 10px 12px;
margin-bottom: 10px;
}}
.sidebar-brand-title {{
font-size: 1.08rem;
font-weight: 800;
color: var(--ce-primary);
margin: 0;
}}
.sidebar-brand-sub {{
font-size: 0.75rem;
color: var(--ce-muted);
margin: 2px 0 0 0;
}}
.corridor-card {{
background: var(--ce-surface);
border: 1.5px solid var(--ce-border);
border-left: 4px solid var(--ce-primary);
border-radius: 8px;
padding: 9px 11px;
margin-bottom: 8px;
box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04);
}}
.corridor-card.alert {{ border-left-color: var(--ce-coral); }}
.corridor-title {{
font-size: 0.80rem;
font-weight: 800;
color: var(--ce-text);
margin-bottom: 4px;
display: flex;
justify-content: space-between;
align-items: center;
gap: 6px;
}}
.corridor-dots {{
display: flex;
gap: 3px;
margin: 4px 0 5px 0;
}}
.c-dot {{
width: 8px;
height: 8px;
border-radius: 50%;
background: #E2E8F0;
display: inline-block;
}}
.c-dot.on-ida {{ background: var(--ce-primary); }}
.c-dot.on-vuelta {{ background: var(--ce-secondary); }}
.corridor-meta {{
font-size: 0.73rem;
color: var(--ce-muted);
font-variant-numeric: tabular-nums;
line-height: 1.38;
}}
.ce-chart-header {{
background: transparent;
padding: 2px 2px 4px 2px;
margin: 6px 0 2px 0;
border-bottom: 1px solid #E2E8F0;
}}
.ce-chart-title {{
font-size: 0.96rem;
font-weight: 800;
color: var(--ce-text);
letter-spacing: -0.01em;
line-height: 1.28;
}}
.ce-chart-sub {{
font-size: 0.77rem;
color: var(--ce-muted);
margin-top: 2px;
line-height: 1.35;
}}
.ce-glossary-grid {{
display: grid;
grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
gap: 10px;
margin: 8px 0 14px 0;
}}
.ce-glossary-card {{
background: var(--ce-surface);
border: 1.5px solid var(--ce-border);
border-left: 4px solid var(--ce-primary);
border-radius: 8px;
padding: 10px 12px;
}}
.ce-glossary-card.real {{ border-left-color: var(--ce-secondary); }}
.ce-glossary-card.sim {{ border-left-color: var(--ce-amber); }}
.ce-glossary-card.alert {{ border-left-color: var(--ce-coral); }}
.ce-glossary-term {{
font-size: 0.82rem;
font-weight: 800;
color: var(--ce-text);
margin-bottom: 3px;
}}
.ce-glossary-desc {{
font-size: 0.77rem;
color: var(--ce-muted);
line-height: 1.4;
}}
</style>
""")
    st.markdown(css, unsafe_allow_html=True)
    return p


def render_source_badge(label: str, kind: str = "") -> str:
    return f"<span class='tech-pill {html.escape(kind)}'>{html.escape(label)}</span>"


def render_hero_banner(title: str, subtitle: str, pills: list[tuple[str, str]] | None = None) -> None:
    pills_html = ""
    if pills:
        inner = "".join(render_source_badge(lbl, cls) for lbl, cls in pills)
        pills_html = f"<div class='ce-pill-row'>{inner}</div>"
    markup = _flat_html(f"""
<div class="ce-hero">
<div class="ce-hero-title">{html.escape(title)}</div>
<p class="ce-hero-sub">{html.escape(subtitle)}</p>
{pills_html}
</div>
""")
    st.markdown(markup, unsafe_allow_html=True)


def render_kpi_card(label: str, value: str, subtitle: str, kind: str = "") -> None:
    markup = _flat_html(f"""
<div class="kpi-card {html.escape(kind)}">
<div class="kpi-label">{html.escape(label)}</div>
<div class="kpi-value">{html.escape(value)}</div>
<div class="kpi-sub">{html.escape(subtitle)}</div>
</div>
""")
    st.markdown(markup, unsafe_allow_html=True)


def render_insight_callout(title: str, body: str, kind: str = "roi") -> None:
    markup = _flat_html(f"""
<div class="ce-callout {html.escape(kind)}">
<div class="ce-callout-title">{html.escape(title)}</div>
<div class="ce-callout-body">{html.escape(body)}</div>
</div>
""")
    st.markdown(markup, unsafe_allow_html=True)


def render_step_grid(steps: list[tuple[str, str, str, str]]) -> None:
    """Render 4-column responsive pedagogical step cards with zero indentation."""
    parts = ["<div class='step-grid'>"]
    for num, title, body, kind in steps:
        parts.append(
            f"<div class='step-card {html.escape(kind)}'>"
            f"<div class='step-num'>{html.escape(num)}</div>"
            f"<div class='step-title'>{html.escape(title)}</div>"
            f"<div class='step-body'>{html.escape(body)}</div>"
            "</div>"
        )
    parts.append("</div>")
    st.markdown("".join(parts), unsafe_allow_html=True)


def render_centered_table(df: pd.DataFrame, max_rows: int = 25, truncate_len: int = 30) -> None:
    """Render a 100% centered HTML table with tabular numerals, hover full-text tooltips, and zero escaped markup."""
    if df.empty:
        st.info("No hay registros disponibles para los filtros seleccionados.")
        return
    view = df.head(max_rows)
    headers = "".join(f"<th>{html.escape(str(c))}</th>" for c in view.columns)
    rows_html = []
    for _, row in view.iterrows():
        cell_parts = []
        for v in row.tolist():
            if pd.isna(v):
                cell_parts.append("<td>—</td>")
            else:
                full_txt = str(v)
                if len(full_txt) > truncate_len:
                    short_txt = full_txt[: truncate_len - 1].rstrip() + "…"
                    cell_parts.append(
                        f"<td><span class='cell-truncate' title='{html.escape(full_txt, quote=True)}'>"
                        f"{html.escape(short_txt)}</span></td>"
                    )
                else:
                    cell_parts.append(f"<td>{html.escape(full_txt)}</td>")
        rows_html.append(f"<tr>{''.join(cell_parts)}</tr>")
    markup = (
        "<div class='bp-table-wrap'>"
        f"<table class='bp-table'><thead><tr>{headers}</tr></thead>"
        f"<tbody>{''.join(rows_html)}</tbody></table></div>"
    )
    st.markdown(markup, unsafe_allow_html=True)


def render_guide_note(text: str) -> None:
    """Render compact plain-Spanish '¿Qué muestra y cómo usarlo?' note without HTML escaping."""
    markup = _flat_html(f"<div class='ce-guide-note'>{html.escape(text)}</div>")
    st.markdown(markup, unsafe_allow_html=True)


def render_demo_export_button(key: str, label: str = "📥 Descargar tabla (.csv)") -> None:
    """Visual showcase export button — never downloads files in Commercial Demo MVP."""
    if st.button(label, key=key):
        st.info(
            "🔒 Exportación CSV deshabilitada en la versión Demo MVP. "
            "Disponible en la licencia comercial completa."
        )


def render_table_legend(items: list[tuple[str, str]], note: str | None = None) -> None:
    """Render mandatory plain-Spanish legend directly beneath every table or map."""
    parts = [f"<strong>{html.escape(k)}:</strong> {html.escape(v)}" for k, v in items]
    extra = f"<div style='margin-top:4px;'><em>{html.escape(note)}</em></div>" if note else ""
    markup = f"<div class='bp-legend'>{' &nbsp;|&nbsp; '.join(parts)}{extra}</div>"
    st.markdown(markup, unsafe_allow_html=True)


def render_chart_header(title: str, subtitle: str = "") -> None:
    """Render clean HTML chart header above st.plotly_chart so titles never collide with modebar."""
    sub_html = f"<div class='ce-chart-sub'>{html.escape(subtitle)}</div>" if subtitle else ""
    markup = _flat_html(f"""
<div class="ce-chart-header">
<div class="ce-chart-title">{html.escape(title)}</div>
{sub_html}
</div>
""")
    st.markdown(markup, unsafe_allow_html=True)


def render_glossary_grid(items: list[tuple[str, str, str]]) -> None:
    """Render compact executive glossary cards (term, description, kind)."""
    parts = ["<div class='ce-glossary-grid'>"]
    for term, desc, kind in items:
        parts.append(
            f"<div class='ce-glossary-card {html.escape(kind)}'>"
            f"<div class='ce-glossary-term'>{html.escape(term)}</div>"
            f"<div class='ce-glossary-desc'>{html.escape(desc)}</div>"
            "</div>"
        )
    parts.append("</div>")
    st.markdown("".join(parts), unsafe_allow_html=True)


def apply_clinical_plotly_layout(
    fig: go.Figure,
    title: str | None = None,
    height: int = 410,
    show_legend: bool = True,
) -> go.Figure:
    """Apply Clinical Executive Light layout with zero title/modebar collision and crisp contrast."""
    p = PALETTE
    has_internal_title = bool(title and str(title).strip())
    title_cfg = (
        dict(
            text=str(title),
            x=0.01,
            y=0.97,
            xanchor="left",
            yanchor="top",
            font=dict(size=14, color=p["text"], family="Plus Jakarta Sans, sans-serif"),
        )
        if has_internal_title
        else None
    )
    top_margin = 56 if has_internal_title else 30
    bottom_margin = 64 if show_legend else 32
    fig.update_layout(
        template="plotly_white",
        title=title_cfg,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor=p["surface"],
        font=dict(color=p["text"], family="Plus Jakarta Sans, sans-serif", size=12),
        height=height,
        showlegend=show_legend,
        margin=dict(t=top_margin, b=bottom_margin, l=54, r=20),
        legend=dict(
            orientation="h",
            yanchor="top",
            y=-0.18,
            xanchor="center",
            x=0.5,
            font=dict(size=11, color=p["axis_text"]),
            bgcolor="rgba(255,255,255,0.88)",
        ),
        hoverlabel=dict(bgcolor=p["surface"], bordercolor=p["primary"], font=dict(color=p["text"], size=12)),
    )
    fig.update_xaxes(
        showgrid=True,
        gridcolor=p["grid"],
        linecolor=p["border"],
        tickfont=dict(color=p["axis_text"], size=11),
        title_font=dict(color=p["text"], size=12),
    )
    fig.update_yaxes(
        showgrid=True,
        gridcolor=p["grid"],
        linecolor=p["border"],
        tickfont=dict(color=p["axis_text"], size=11),
        title_font=dict(color=p["text"], size=12),
    )
    return fig
