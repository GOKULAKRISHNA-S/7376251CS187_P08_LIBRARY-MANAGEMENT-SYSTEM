"""Centralized Dark / Light theme system for Library Management System.

Provides:
- Session-state theme management (Dark Mode default).
- Single CSS stylesheet generator with zero duplication across pages.
- Plotly chart theming helper for crisp readability in both modes.
"""

from typing import Dict

import plotly.graph_objects as go
import streamlit as st

THEME_DARK = "Dark Mode"
THEME_LIGHT = "Light Mode"
THEME_OPTIONS = (THEME_DARK, THEME_LIGHT)
SESSION_KEY = "theme"

THEMES: Dict[str, Dict[str, str]] = {
    THEME_DARK: {
        "bg": "#0B1120",
        "header_bg": "rgba(11, 17, 32, 0.92)",
        "sidebar_bg": "#060B16",
        "sidebar_border": "#1E293B",
        "sidebar_text": "#E2E8F0",
        "sidebar_muted": "#94A3B8",
        "sidebar_hover": "rgba(59, 130, 246, 0.18)",
        "card_bg": "#111827",
        "card_border": "#1F2937",
        "card_shadow": "0 2px 8px rgba(0, 0, 0, 0.35)",
        "card_hover_shadow": "0 6px 18px rgba(0, 0, 0, 0.48)",
        "surface_alt": "#1E293B",
        "input_bg": "#0F172A",
        "input_border": "#334155",
        "text": "#F8FAFC",
        "text_secondary": "#CBD5E1",
        "text_muted": "#94A3B8",
        "accent": "#3B82F6",
        "accent_hover": "#2563EB",
        "accent_soft": "rgba(59, 130, 246, 0.16)",
        "grid": "#263244",
        "chart_primary": "#3B82F6",
        "chart_secondary": "#10B981",
        "chart_avail": "#3B82F6",
        "chart_borrowed": "#475569",
        "chart_danger": "#F87171",
        "chart_limit": "#94A3B8",
        "alert_ok_bg": "rgba(16, 185, 129, 0.16)",
        "alert_ok_border": "rgba(16, 185, 129, 0.45)",
        "alert_ok_text": "#A7F3D0",
        "alert_warn_bg": "rgba(245, 158, 11, 0.16)",
        "alert_warn_border": "rgba(245, 158, 11, 0.45)",
        "alert_warn_text": "#FDE68A",
        "alert_err_bg": "rgba(239, 68, 68, 0.16)",
        "alert_err_border": "rgba(239, 68, 68, 0.45)",
        "alert_err_text": "#FECACA",
        "alert_info_bg": "rgba(59, 130, 246, 0.16)",
        "alert_info_border": "rgba(59, 130, 246, 0.45)",
        "alert_info_text": "#BFDBFE",
        "kpi_danger_text": "#F87171",
        "color_scheme": "dark",
    },
    THEME_LIGHT: {
        "bg": "#F4F6F9",
        "header_bg": "rgba(244, 246, 249, 0.92)",
        "sidebar_bg": "#FFFFFF",
        "sidebar_border": "#E2E8F0",
        "sidebar_text": "#0F172A",
        "sidebar_muted": "#64748B",
        "sidebar_hover": "rgba(37, 99, 235, 0.08)",
        "card_bg": "#FFFFFF",
        "card_border": "#E2E8F0",
        "card_shadow": "0 1px 3px rgba(15, 23, 42, 0.05), 0 4px 12px rgba(15, 23, 42, 0.03)",
        "card_hover_shadow": "0 4px 14px rgba(15, 23, 42, 0.08)",
        "surface_alt": "#F1F5F9",
        "input_bg": "#FFFFFF",
        "input_border": "#CBD5E1",
        "text": "#0F172A",
        "text_secondary": "#334155",
        "text_muted": "#64748B",
        "accent": "#2563EB",
        "accent_hover": "#1D4ED8",
        "accent_soft": "rgba(37, 99, 235, 0.10)",
        "grid": "#E2E8F0",
        "chart_primary": "#2563EB",
        "chart_secondary": "#10B981",
        "chart_avail": "#2563EB",
        "chart_borrowed": "#0F1E3A",
        "chart_danger": "#DC2626",
        "chart_limit": "#64748B",
        "alert_ok_bg": "#ECFDF5",
        "alert_ok_border": "#A7F3D0",
        "alert_ok_text": "#065F46",
        "alert_warn_bg": "#FFFBEB",
        "alert_warn_border": "#FDE68A",
        "alert_warn_text": "#92400E",
        "alert_err_bg": "#FEF2F2",
        "alert_err_border": "#FECACA",
        "alert_err_text": "#991B1B",
        "alert_info_bg": "#EFF6FF",
        "alert_info_border": "#BFDBFE",
        "alert_info_text": "#1E40AF",
        "kpi_danger_text": "#DC2626",
        "color_scheme": "light",
    },
}


def init_theme() -> str:
    """Initialize theme in session state (defaults to Dark Mode)."""
    if SESSION_KEY not in st.session_state or st.session_state[SESSION_KEY] not in THEMES:
        st.session_state[SESSION_KEY] = THEME_DARK
    return st.session_state[SESSION_KEY]


def get_theme_name() -> str:
    """Return the active theme name."""
    return init_theme()


def get_palette() -> Dict[str, str]:
    """Return semantic color tokens for the currently active theme."""
    return THEMES[get_theme_name()]


def inject_theme_css() -> None:
    """Inject one centralized stylesheet matching the active theme."""
    p = get_palette()
    st.markdown(
        f"""
        <style>
            :root {{
                color-scheme: {p['color_scheme']};
            }}

            /* Main app canvas & header */
            .stApp {{
                background-color: {p['bg']};
                color: {p['text']};
                font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            }}
            header[data-testid="stHeader"] {{
                background-color: {p['header_bg']};
            }}
            .block-container {{
                padding-top: 1.75rem;
                padding-bottom: 2.5rem;
                max-width: 1400px;
            }}

            /* Typography */
            .stApp h1, .stApp h2, .stApp h3, .stApp h4,
            .stApp p, .stApp label, .stApp [data-testid="stMarkdownContainer"] {{
                color: {p['text']};
            }}
            .stApp [data-testid="stCaptionContainer"],
            .stApp [data-testid="stCaptionContainer"] * {{
                color: {p['text_muted']} !important;
            }}

            /* Sidebar */
            [data-testid="stSidebar"] {{
                background-color: {p['sidebar_bg']};
                border-right: 1px solid {p['sidebar_border']};
            }}
            [data-testid="stSidebar"] * {{
                color: {p['sidebar_text']};
            }}
            [data-testid="stSidebarNav"] a {{
                border-radius: 8px;
                margin: 2px 6px;
                padding: 0.45rem 0.75rem;
            }}
            [data-testid="stSidebarNav"] a:hover {{
                background-color: {p['sidebar_hover']};
            }}
            [data-testid="stSidebarNav"] a[aria-current="page"] {{
                background-color: {p['accent']};
                font-weight: 600;
            }}
            [data-testid="stSidebarNav"] a[aria-current="page"] span,
            [data-testid="stSidebarNav"] a[aria-current="page"] svg {{
                color: #FFFFFF !important;
                fill: #FFFFFF !important;
            }}
            [data-testid="stSidebar"] hr {{
                border-color: {p['sidebar_border']};
            }}

            /* Sidebar brand & DB pill */
            .sidebar-brand {{
                padding: 0.2rem 0.25rem 0.4rem 0.25rem;
            }}
            .sidebar-brand-title {{
                font-size: 1.12rem;
                font-weight: 700;
                color: {p['sidebar_text']} !important;
                letter-spacing: -0.01em;
                margin: 0;
            }}
            .sidebar-brand-sub {{
                font-size: 0.78rem;
                color: {p['sidebar_muted']} !important;
                margin-top: 2px;
            }}
            .theme-label {{
                font-size: 0.72rem;
                font-weight: 600;
                text-transform: uppercase;
                letter-spacing: 0.05em;
                color: {p['sidebar_muted']} !important;
                margin-bottom: 0.3rem;
            }}
            .db-pill {{
                display: block;
                width: 100%;
                padding: 0.6rem 0.75rem;
                border-radius: 8px;
                font-size: 0.8rem;
                line-height: 1.35;
                margin-top: 0.4rem;
            }}
            .db-pill-ok {{
                background-color: {p['alert_ok_bg']};
                border: 1px solid {p['alert_ok_border']};
                color: {p['alert_ok_text']} !important;
            }}
            .db-pill-ok strong {{
                color: {p['alert_ok_text']} !important;
            }}
            .db-pill-err {{
                background-color: {p['alert_err_bg']};
                border: 1px solid {p['alert_err_border']};
                color: {p['alert_err_text']} !important;
            }}
            .db-pill-err strong {{
                color: {p['alert_err_text']} !important;
            }}

            /* Page header */
            .page-title {{
                font-size: 1.85rem;
                font-weight: 700;
                color: {p['text']} !important;
                letter-spacing: -0.02em;
                margin: 0;
            }}
            .page-subtitle {{
                font-size: 0.96rem;
                color: {p['text_muted']} !important;
                margin-top: 0.25rem;
                margin-bottom: 1.2rem;
            }}

            /* KPI cards */
            .kpi-card {{
                background-color: {p['card_bg']};
                border: 1px solid {p['card_border']};
                border-radius: 12px;
                padding: 1.1rem 1.2rem;
                box-shadow: {p['card_shadow']};
                height: 100%;
            }}
            .kpi-card:hover {{
                box-shadow: {p['card_hover_shadow']};
            }}
            .kpi-label {{
                font-size: 0.78rem;
                font-weight: 600;
                text-transform: uppercase;
                letter-spacing: 0.04em;
                color: {p['text_muted']} !important;
                margin-bottom: 0.45rem;
            }}
            .kpi-value {{
                font-size: 1.9rem;
                font-weight: 700;
                color: {p['text']} !important;
                line-height: 1.1;
                margin-bottom: 0.35rem;
            }}
            .kpi-value-alert {{
                color: {p['kpi_danger_text']} !important;
            }}
            .kpi-meta {{
                font-size: 0.78rem;
                color: {p['text_muted']} !important;
            }}
            .kpi-accent-blue {{ border-top: 3px solid {p['accent']}; }}
            .kpi-accent-green {{ border-top: 3px solid #10B981; }}
            .kpi-accent-indigo {{ border-top: 3px solid #6366F1; }}
            .kpi-accent-slate {{ border-top: 3px solid #64748B; }}
            .kpi-accent-sky {{ border-top: 3px solid #0EA5E9; }}
            .kpi-accent-red {{ border-top: 3px solid {p['chart_danger']}; }}

            /* Section cards & bordered containers */
            [data-testid="stVerticalBlockBorderWrapper"] {{
                background-color: {p['card_bg']};
                border-color: {p['card_border']} !important;
                border-radius: 12px;
                box-shadow: {p['card_shadow']};
            }}
            .section-title {{
                font-size: 1rem;
                font-weight: 600;
                color: {p['text']} !important;
                margin: 0 0 0.15rem 0;
            }}
            .section-subtitle {{
                font-size: 0.8rem;
                color: {p['text_muted']} !important;
                margin: 0 0 0.5rem 0;
            }}

            /* Empty state */
            .empty-state {{
                text-align: center;
                padding: 2.25rem 1rem;
                color: {p['text_muted']} !important;
                font-size: 0.9rem;
                border: 1px dashed {p['input_border']};
                border-radius: 10px;
                background-color: {p['surface_alt']};
                margin: 0.75rem 0;
            }}

            /* Buttons */
            .stButton > button,
            .stDownloadButton > button,
            [data-testid="stFormSubmitButton"] > button {{
                border-radius: 8px;
                font-weight: 500;
                border: 1px solid {p['input_border']};
                background-color: {p['surface_alt']};
                color: {p['text']};
            }}
            .stButton > button[kind="primary"],
            [data-testid="stFormSubmitButton"] > button[kind="primary"] {{
                background-color: {p['accent']};
                border-color: {p['accent']};
                color: #FFFFFF !important;
            }}
            .stButton > button[kind="primary"]:hover,
            [data-testid="stFormSubmitButton"] > button[kind="primary"]:hover {{
                background-color: {p['accent_hover']};
                border-color: {p['accent_hover']};
            }}
            .stButton > button:hover,
            .stDownloadButton > button:hover {{
                border-color: {p['accent']};
            }}

            /* Inputs, selects, date inputs */
            .stTextInput input,
            .stNumberInput input,
            .stDateInput input,
            .stTextArea textarea {{
                background-color: {p['input_bg']} !important;
                color: {p['text']} !important;
                border-color: {p['input_border']} !important;
            }}
            [data-baseweb="select"] > div {{
                background-color: {p['input_bg']} !important;
                border-color: {p['input_border']} !important;
                color: {p['text']} !important;
            }}
            [data-baseweb="select"] * {{
                color: {p['text']} !important;
            }}
            [data-baseweb="popover"],
            [data-baseweb="menu"],
            [role="listbox"] {{
                background-color: {p['card_bg']} !important;
                border-color: {p['card_border']} !important;
                color: {p['text']} !important;
            }}
            [role="option"]:hover {{
                background-color: {p['accent_soft']} !important;
            }}

            /* Tabs */
            [data-baseweb="tab-list"] {{
                gap: 0.35rem;
                border-bottom: 1px solid {p['card_border']};
            }}
            [data-baseweb="tab"] {{
                border-radius: 8px 8px 0 0;
                font-weight: 500;
                color: {p['text_muted']} !important;
                background-color: transparent !important;
            }}
            [data-baseweb="tab"][aria-selected="true"] {{
                color: {p['accent']} !important;
            }}

            /* Metrics */
            [data-testid="stMetric"] {{
                background-color: {p['surface_alt']};
                border: 1px solid {p['card_border']};
                border-radius: 10px;
                padding: 0.65rem 0.9rem;
            }}
            [data-testid="stMetricLabel"] * {{
                color: {p['text_muted']} !important;
            }}
            [data-testid="stMetricValue"] * {{
                color: {p['text']} !important;
            }}

            /* Tables / Dataframes */
            [data-testid="stDataFrame"] {{
                border: 1px solid {p['card_border']};
                border-radius: 10px;
                overflow: hidden;
            }}

            /* Dialogs / Modals */
            [data-testid="stDialog"] [role="dialog"],
            [role="dialog"] {{
                background-color: {p['card_bg']} !important;
                border: 1px solid {p['card_border']} !important;
                color: {p['text']} !important;
            }}
            [role="dialog"] * {{
                color: {p['text']};
            }}

            /* Forms */
            [data-testid="stForm"] {{
                background-color: {p['card_bg']};
                border-color: {p['card_border']};
            }}

            /* Alerts (success / warning / error / info) */
            [data-testid="stAlert"] {{
                border-radius: 10px;
            }}
            [data-testid="stNotificationContentSuccess"],
            div[data-baseweb="notification"]:has([data-testid="stNotificationContentSuccess"]) {{
                background-color: {p['alert_ok_bg']} !important;
                border-color: {p['alert_ok_border']} !important;
                color: {p['alert_ok_text']} !important;
            }}
            div[data-baseweb="notification"]:has([data-testid="stNotificationContentWarning"]) {{
                background-color: {p['alert_warn_bg']} !important;
                border-color: {p['alert_warn_border']} !important;
                color: {p['alert_warn_text']} !important;
            }}
            div[data-baseweb="notification"]:has([data-testid="stNotificationContentError"]) {{
                background-color: {p['alert_err_bg']} !important;
                border-color: {p['alert_err_border']} !important;
                color: {p['alert_err_text']} !important;
            }}
            div[data-baseweb="notification"]:has([data-testid="stNotificationContentInfo"]) {{
                background-color: {p['alert_info_bg']} !important;
                border-color: {p['alert_info_border']} !important;
                color: {p['alert_info_text']} !important;
            }}

            /* Radio & Checkbox labels */
            .stRadio label, .stCheckbox label {{
                color: {p['text_secondary']} !important;
            }}

            /* Responsive layout */
            @media (max-width: 768px) {{
                .block-container {{
                    padding-top: 1rem;
                    padding-left: 0.9rem;
                    padding-right: 0.9rem;
                }}
                .page-title {{
                    font-size: 1.45rem;
                }}
                .kpi-value {{
                    font-size: 1.55rem;
                }}
            }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def apply_plotly_theme(fig: go.Figure) -> go.Figure:
    """Style any Plotly figure to match the active Dark/Light theme."""
    p = get_palette()
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color=p["text"], size=12),
        legend=dict(font=dict(color=p["text_secondary"])),
        xaxis=dict(
            gridcolor=p["grid"],
            tickfont=dict(color=p["text_secondary"]),
            title_font=dict(color=p["text_secondary"]),
        ),
        yaxis=dict(
            gridcolor=p["grid"],
            tickfont=dict(color=p["text_secondary"]),
            title_font=dict(color=p["text_secondary"]),
        ),
    )
    return fig
