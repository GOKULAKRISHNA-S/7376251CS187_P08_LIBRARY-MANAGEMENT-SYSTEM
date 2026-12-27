"""Library Management System - Streamlit Application Entrypoint."""

import streamlit as st

from database.connection import test_connection
from utils.theme import (
    SESSION_KEY,
    THEME_OPTIONS,
    init_theme,
    inject_theme_css,
)

st.set_page_config(
    page_title="Library Management System",
    page_icon=":material/local_library:",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Initialize theme state (Dark Mode default) and apply centralized CSS once.
init_theme()


@st.cache_data(ttl=15, show_spinner=False)
def _cached_db_status() -> dict:
    """Cache sidebar connection health briefly to avoid redundant connections."""
    return test_connection()


# Sidebar navigation (8 sections)
pages = [
    st.Page("pages/dashboard.py", title="Dashboard", icon=":material/dashboard:", default=True),
    st.Page("pages/books.py", title="Books", icon=":material/menu_book:"),
    st.Page("pages/members.py", title="Members", icon=":material/groups:"),
    st.Page("pages/circulation.py", title="Issue & Return", icon=":material/swap_horiz:"),
    st.Page("pages/borrowed_books.py", title="Borrowed Books", icon=":material/outbound:"),
    st.Page("pages/returned_books.py", title="Returned Books", icon=":material/assignment_turned_in:"),
    st.Page("pages/reports.py", title="Reports", icon=":material/bar_chart:"),
    st.Page("pages/settings.py", title="Settings", icon=":material/settings:"),
]

current_page = st.navigation(pages)

with st.sidebar:
    st.markdown(
        """
        <div class="sidebar-brand">
            <p class="sidebar-brand-title">Library Manager</p>
            <div class="sidebar-brand-sub">MySQL Operations Console</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.divider()

    def _on_theme_change() -> None:
        st.session_state[SESSION_KEY] = st.session_state["_theme_selector"]

    st.markdown('<div class="theme-label">Appearance</div>', unsafe_allow_html=True)
    st.radio(
        "Theme",
        options=list(THEME_OPTIONS),
        index=THEME_OPTIONS.index(st.session_state[SESSION_KEY]),
        horizontal=True,
        label_visibility="collapsed",
        key="_theme_selector",
        on_change=_on_theme_change,
    )

    st.divider()

    db_status = _cached_db_status()
    if db_status["connected"]:
        st.markdown(
            f"""
            <div class="db-pill db-pill-ok">
                <strong>Connected</strong><br/>
                DB: {db_status['database']} &middot; MySQL {db_status['version']}
            </div>
            """,
            unsafe_allow_html=True,
        )
    else:
        st.markdown(
            """
            <div class="db-pill db-pill-err">
                <strong>Database Disconnected</strong><br/>
                Check .env configuration and MySQL service.
            </div>
            """,
            unsafe_allow_html=True,
        )

# Inject CSS after the theme switcher so the latest selection applies immediately.
inject_theme_css()

current_page.run()
