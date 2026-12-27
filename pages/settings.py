"""Settings & System Diagnostics page (read-only, no credentials exposed)."""

import streamlit as st

from database.connection import DatabaseError, test_connection
from services.report_service import get_table_counts
from utils.fine_calculation import BORROW_LIMIT_DAYS, FINE_PER_OVERDUE_DAY
from services.issue_service import MAX_ACTIVE_LOANS


def _render_kpi_card(label: str, value: str, meta: str, accent_class: str) -> None:
    st.markdown(
        f"""
        <div class="kpi-card {accent_class}">
            <div class="kpi-label">{label}</div>
            <div class="kpi-value">{value}</div>
            <div class="kpi-meta">{meta}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_settings_page() -> None:
    """Render system diagnostics, database status, and library rules overview."""
    header_col, action_col = st.columns([5, 1], vertical_alignment="center")
    with header_col:
        st.markdown(
            """
            <h1 class="page-title">Settings</h1>
            <p class="page-subtitle">Database health, inventory counts, and active library policy rules.</p>
            """,
            unsafe_allow_html=True,
        )
    with action_col:
        if st.button("Refresh", icon=":material/refresh:", width="stretch", type="primary"):
            st.cache_data.clear()
            st.rerun()

    with st.spinner("Checking database connection..."):
        status = test_connection()

    with st.container(border=True):
        st.markdown('<p class="section-title">Database Connection</p>', unsafe_allow_html=True)
        st.markdown(
            '<p class="section-subtitle">Credentials are loaded securely from environment variables and are never shown in the UI.</p>',
            unsafe_allow_html=True,
        )
        if status["connected"]:
            st.success(
                f"Connected to database **{status['database']}** · MySQL Server **{status['version']}**"
            )
        else:
            st.error("Unable to reach the MySQL database. Verify the service is running and check your `.env` file.")

        c_btn1, c_btn2, _ = st.columns([1.4, 1.4, 3])
        with c_btn1:
            if st.button("Test Connection", icon=":material/cable:", width="stretch"):
                st.cache_data.clear()
                recheck = test_connection()
                if recheck["connected"]:
                    st.toast("MySQL connection verified successfully.", icon=":material/check_circle:")
                else:
                    st.toast("Database connection failed.", icon=":material/error:")
        with c_btn2:
            if st.button("Clear Cache", icon=":material/cleaning_services:", width="stretch"):
                st.cache_data.clear()
                st.toast("Application cache cleared.", icon=":material/check_circle:")

    if status["connected"]:
        try:
            with st.spinner("Loading table diagnostics..."):
                counts = get_table_counts()
            st.markdown("<div style='height: 0.75rem;'></div>", unsafe_allow_html=True)
            k1, k2, k3 = st.columns(3)
            with k1:
                _render_kpi_card("Books Table", f"{counts['books']:,}", "Catalog records", "kpi-accent-blue")
            with k2:
                _render_kpi_card("Members Table", f"{counts['members']:,}", "Registered profiles", "kpi-accent-green")
            with k3:
                _render_kpi_card("Issues Table", f"{counts['issues']:,}", "Issue & return history", "kpi-accent-indigo")
        except DatabaseError as exc:
            st.warning(str(exc))

    st.markdown("<div style='height: 0.75rem;'></div>", unsafe_allow_html=True)

    with st.container(border=True):
        st.markdown('<p class="section-title">Active Library Policy Rules</p>', unsafe_allow_html=True)
        st.markdown(
            '<p class="section-subtitle">Enforced consistently across both the web application and database transactions.</p>',
            unsafe_allow_html=True,
        )
        r1, r2, r3 = st.columns(3)
        r1.metric("Borrowing Period", f"{BORROW_LIMIT_DAYS} days")
        r2.metric("Overdue Fine Rate", f"Rs. {FINE_PER_OVERDUE_DAY} / day")
        r3.metric("Max Active Loans / Member", f"{MAX_ACTIVE_LOANS} books")

        st.markdown(
            """
            - **Concurrency Safety:** Issue and return transactions use `SELECT ... FOR UPDATE` row locks with atomic commit/rollback.
            - **Deletion Protection:** Books and members with borrowing history in `issues` cannot be deleted.
            - **Inventory Integrity:** Manual availability edits are locked while copies are currently borrowed.
            - **No File Persistence:** All application data is stored exclusively in MySQL (`library_db`).
            """
        )


if __name__ == "__main__":
    render_settings_page()
