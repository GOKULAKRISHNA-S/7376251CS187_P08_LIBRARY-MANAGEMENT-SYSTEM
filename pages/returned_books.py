"""Returned Books report page backed directly by MySQL."""

from datetime import date

import plotly.graph_objects as go
import streamlit as st

from database.connection import DatabaseError, test_connection
from services.member_service import get_departments
from services.report_service import get_returned_books_report
from utils.theme import apply_plotly_theme, get_palette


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


def render_returned_books_page() -> None:
    """Render Returned Books history report with filters, charts, and CSV export."""
    header_col, action_col = st.columns([5, 1], vertical_alignment="center")
    with header_col:
        st.markdown(
            """
            <h1 class="page-title">Returned Books</h1>
            <p class="page-subtitle">Completed loans with borrowing duration and fines calculated at return.</p>
            """,
            unsafe_allow_html=True,
        )
    with action_col:
        if st.button("Refresh", icon=":material/refresh:", width="stretch", type="primary"):
            st.cache_data.clear()
            st.rerun()

    status = test_connection()
    if not status["connected"]:
        st.error(f"Database connection unavailable: {status['error']}")
        st.stop()

    try:
        departments = get_departments()
    except DatabaseError as exc:
        st.error(f"Unable to load filters: {exc}")
        st.stop()

    with st.container(border=True):
        f1, f2, f3, f4 = st.columns([2, 2, 1.4, 1.4])
        with f1:
            book_search = st.text_input("Book Title", placeholder="Search title...")
        with f2:
            member_search = st.text_input("Member Name", placeholder="Search member...")
        with f3:
            department = st.selectbox("Department", ["All"] + departments)
        with f4:
            overdue_status = st.selectbox("Return Status", ["All", "Returned On Time", "Returned Late"])

        d1, d2 = st.columns(2)
        with d1:
            issue_from = st.date_input("Issued From (optional)", value=None)
        with d2:
            issue_to = st.date_input("Issued To (optional)", value=None)

    try:
        df = get_returned_books_report(
            book_search=book_search,
            member_search=member_search,
            department=department,
            issue_date_from=issue_from,
            issue_date_to=issue_to,
            overdue_status=overdue_status,
        )
    except DatabaseError as exc:
        st.error(f"Unable to load returned books report: {exc}")
        st.stop()

    total_returned = len(df)
    total_fines = int(df["fine"].sum()) if not df.empty else 0
    late_returns = int((df["borrowing_duration"] > 14).sum()) if not df.empty else 0
    avg_duration = round(float(df["borrowing_duration"].mean()), 1) if not df.empty else 0.0

    k1, k2, k3, k4 = st.columns(4)
    with k1:
        _render_kpi_card("Returned Books", f"{total_returned:,}", "Completed loans", "kpi-accent-green")
    with k2:
        _render_kpi_card("Late Returns", f"{late_returns:,}", "Duration > 14 days", "kpi-accent-red")
    with k3:
        _render_kpi_card("Total Fines", f"Rs. {total_fines:,}", "Calculated at return", "kpi-accent-blue")
    with k4:
        _render_kpi_card("Avg. Duration", f"{avg_duration} d", "Days borrowed per loan", "kpi-accent-slate")

    st.markdown("<div style='height: 0.75rem;'></div>", unsafe_allow_html=True)

    with st.container(border=True):
        top_l, top_r = st.columns([4, 1.3], vertical_alignment="center")
        with top_l:
            st.markdown('<p class="section-title">Returned Books History</p>', unsafe_allow_html=True)
        with top_r:
            csv_bytes = df.to_csv(index=False).encode("utf-8")
            st.download_button(
                "Download CSV",
                data=csv_bytes,
                file_name=f"returned_books_{date.today().isoformat()}.csv",
                mime="text/csv",
                icon=":material/download:",
                width="stretch",
                disabled=df.empty,
            )

        if df.empty:
            st.markdown(
                '<div class="empty-state">No returned books match your current filters.</div>',
                unsafe_allow_html=True,
            )
        else:
            st.dataframe(
                df[
                    [
                        "issue_id",
                        "title",
                        "member_name",
                        "issue_date",
                        "return_date",
                        "borrowing_duration",
                        "fine",
                        "status",
                    ]
                ],
                width="stretch",
                hide_index=True,
                column_config={
                    "issue_id": st.column_config.NumberColumn("Issue ID", format="%d"),
                    "title": "Book Title",
                    "member_name": "Member Name",
                    "issue_date": st.column_config.DateColumn("Issue Date", format="DD-MM-YYYY"),
                    "return_date": st.column_config.DateColumn("Return Date", format="DD-MM-YYYY"),
                    "borrowing_duration": st.column_config.NumberColumn("Borrowing Duration (Days)", format="%d"),
                    "fine": st.column_config.NumberColumn("Fine at Return", format="Rs. %d"),
                    "status": "Status",
                },
            )

    if not df.empty:
        with st.container(border=True):
            st.markdown('<p class="section-title">Borrowing Duration vs. Fine</p>', unsafe_allow_html=True)
            p = get_palette()
            fig = go.Figure(
                data=[
                    go.Bar(
                        x=df["title"],
                        y=df["borrowing_duration"],
                        marker_color=p["chart_secondary"],
                        text=df["borrowing_duration"],
                        textposition="outside",
                        hovertemplate="<b>%{x}</b><br>Duration: %{y} days<extra></extra>",
                    )
                ]
            )
            fig.add_hline(y=14, line_dash="dash", line_color=p["chart_limit"], annotation_text="14-day limit")
            fig.update_layout(
                height=290,
                margin=dict(l=10, r=10, t=20, b=10),
                yaxis=dict(title="Days"),
                xaxis=dict(title=None),
            )
            fig = apply_plotly_theme(fig)
            st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})


if __name__ == "__main__":
    render_returned_books_page()
