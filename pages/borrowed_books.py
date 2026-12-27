"""Borrowed Books report page backed directly by MySQL."""

from datetime import date

import plotly.graph_objects as go
import streamlit as st

from database.connection import DatabaseError, test_connection
from services.member_service import get_departments
from services.report_service import get_borrowed_books_report
from utils.theme import apply_plotly_theme, get_palette


def _render_kpi_card(label: str, value: str, meta: str, accent_class: str, alert: bool = False) -> None:
    val_class = "kpi-value kpi-value-alert" if alert else "kpi-value"
    st.markdown(
        f"""
        <div class="kpi-card {accent_class}">
            <div class="kpi-label">{label}</div>
            <div class="{val_class}">{value}</div>
            <div class="kpi-meta">{meta}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_borrowed_books_page() -> None:
    """Render Borrowed Books report with live filters, charts, and CSV export."""
    header_col, action_col = st.columns([5, 1], vertical_alignment="center")
    with header_col:
        st.markdown(
            """
            <h1 class="page-title">Borrowed Books</h1>
            <p class="page-subtitle">All currently active loans with live borrowed days and accrued overdue fines.</p>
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
            overdue_status = st.selectbox("Overdue Status", ["All", "Overdue Only", "On Time"])

        d1, d2, d3 = st.columns(3)
        with d1:
            issue_from = st.date_input("Issued From (optional)", value=None)
        with d2:
            issue_to = st.date_input("Issued To (optional)", value=None)
        with d3:
            as_of = st.date_input("Calculate As Of", value=date.today())

    try:
        df = get_borrowed_books_report(
            as_of_date=as_of,
            book_search=book_search,
            member_search=member_search,
            department=department,
            issue_date_from=issue_from,
            issue_date_to=issue_to,
            overdue_status=overdue_status,
        )
    except DatabaseError as exc:
        st.error(f"Unable to load borrowed books report: {exc}")
        st.stop()

    total_active = len(df)
    overdue_count = int((df["status"] == "Overdue").sum()) if not df.empty else 0
    total_fine = int(df["current_fine"].sum()) if not df.empty else 0
    avg_days = round(float(df["borrowed_days"].mean()), 1) if not df.empty else 0.0

    k1, k2, k3, k4 = st.columns(4)
    with k1:
        _render_kpi_card("Active Loans", f"{total_active:,}", "Unreturned books", "kpi-accent-indigo")
    with k2:
        _render_kpi_card("Overdue", f"{overdue_count:,}", "Borrowed > 14 days", "kpi-accent-red", alert=overdue_count > 0)
    with k3:
        _render_kpi_card("Accrued Fines", f"Rs. {total_fine:,}", "At Rs. 2 / overdue day", "kpi-accent-blue")
    with k4:
        _render_kpi_card("Avg. Days Held", f"{avg_days}", "Average borrowing duration", "kpi-accent-slate")

    st.markdown("<div style='height: 0.75rem;'></div>", unsafe_allow_html=True)

    with st.container(border=True):
        top_l, top_r = st.columns([4, 1.3], vertical_alignment="center")
        with top_l:
            st.markdown('<p class="section-title">Active Borrowed Books</p>', unsafe_allow_html=True)
        with top_r:
            csv_bytes = df.to_csv(index=False).encode("utf-8")
            st.download_button(
                "Download CSV",
                data=csv_bytes,
                file_name=f"borrowed_books_{as_of.isoformat()}.csv",
                mime="text/csv",
                icon=":material/download:",
                width="stretch",
                disabled=df.empty,
            )

        if df.empty:
            st.markdown(
                '<div class="empty-state">No active borrowed books match your current filters.</div>',
                unsafe_allow_html=True,
            )
        else:
            st.dataframe(
                df[
                    [
                        "issue_id",
                        "book_id",
                        "title",
                        "member_id",
                        "member_name",
                        "issue_date",
                        "borrowed_days",
                        "overdue_days",
                        "current_fine",
                        "status",
                    ]
                ],
                width="stretch",
                hide_index=True,
                column_config={
                    "issue_id": st.column_config.NumberColumn("Issue ID", format="%d"),
                    "book_id": "Book ID",
                    "title": "Book Title",
                    "member_id": "Member ID",
                    "member_name": "Member Name",
                    "issue_date": st.column_config.DateColumn("Issue Date", format="DD-MM-YYYY"),
                    "borrowed_days": st.column_config.NumberColumn("Borrowed Days", format="%d"),
                    "overdue_days": st.column_config.NumberColumn("Overdue Days", format="%d"),
                    "current_fine": st.column_config.NumberColumn("Current Fine", format="Rs. %d"),
                    "status": "Status",
                },
            )

    if not df.empty:
        with st.container(border=True):
            st.markdown('<p class="section-title">Borrowed Days by Active Loan</p>', unsafe_allow_html=True)
            p = get_palette()
            chart_df = df.copy()
            chart_df["label"] = chart_df["book_id"] + " (" + chart_df["member_id"] + ")"
            colors = [p["chart_danger"] if s == "Overdue" else p["chart_primary"] for s in chart_df["status"]]
            fig = go.Figure(
                data=[
                    go.Bar(
                        x=chart_df["label"],
                        y=chart_df["borrowed_days"],
                        marker_color=colors,
                        text=chart_df["borrowed_days"],
                        textposition="outside",
                        hovertemplate="<b>%{x}</b><br>Borrowed Days: %{y}<extra></extra>",
                    )
                ]
            )
            fig.add_hline(y=14, line_dash="dash", line_color=p["chart_limit"], annotation_text="14-day limit")
            fig.update_layout(
                height=300,
                margin=dict(l=10, r=10, t=20, b=10),
                yaxis=dict(title="Days"),
                xaxis=dict(title=None),
            )
            fig = apply_plotly_theme(fig)
            st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})


if __name__ == "__main__":
    render_borrowed_books_page()
