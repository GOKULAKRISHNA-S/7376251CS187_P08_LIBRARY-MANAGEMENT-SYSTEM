"""Overdue Report page backed directly by MySQL."""

from datetime import date

import plotly.graph_objects as go
import streamlit as st

from database.connection import DatabaseError, test_connection
from services.member_service import get_departments
from services.report_service import get_overdue_report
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


def render_overdue_report_page() -> None:
    """Render Overdue Report excluding returned and future-dated issues."""
    header_col, action_col = st.columns([5, 1], vertical_alignment="center")
    with header_col:
        st.markdown(
            """
            <h1 class="page-title">Overdue Report</h1>
            <p class="page-subtitle">Active loans exceeding the 14-day borrowing limit (Rs. 2 per overdue day).</p>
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
            as_of = st.date_input("Report Date", value=date.today())

        d1, d2 = st.columns(2)
        with d1:
            issue_from = st.date_input("Issued From (optional)", value=None)
        with d2:
            issue_to = st.date_input("Issued To (optional)", value=None)

    try:
        df = get_overdue_report(
            as_of_date=as_of,
            book_search=book_search,
            member_search=member_search,
            department=department,
            issue_date_from=issue_from,
            issue_date_to=issue_to,
        )
    except DatabaseError as exc:
        st.error(f"Unable to load overdue report: {exc}")
        st.stop()

    overdue_count = len(df)
    total_fines = int(df["current_fine"].sum()) if not df.empty else 0
    max_overdue = int(df["overdue_days"].max()) if not df.empty else 0
    affected_members = int(df["member_id"].nunique()) if not df.empty else 0

    k1, k2, k3, k4 = st.columns(4)
    with k1:
        _render_kpi_card("Overdue Books", f"{overdue_count:,}", "Active > 14 days", "kpi-accent-red", alert=overdue_count > 0)
    with k2:
        _render_kpi_card("Total Fines Due", f"Rs. {total_fines:,}", "Rs. 2 / overdue day", "kpi-accent-blue")
    with k3:
        _render_kpi_card("Max Overdue Days", f"{max_overdue}", "Longest overdue loan", "kpi-accent-indigo")
    with k4:
        _render_kpi_card("Affected Members", f"{affected_members:,}", "Unique members overdue", "kpi-accent-slate")

    st.markdown("<div style='height: 0.75rem;'></div>", unsafe_allow_html=True)

    with st.container(border=True):
        top_l, top_r = st.columns([4, 1.3], vertical_alignment="center")
        with top_l:
            st.markdown('<p class="section-title">Overdue Books Details</p>', unsafe_allow_html=True)
            st.markdown(
                '<p class="section-subtitle">Excludes returned records and future issue dates.</p>',
                unsafe_allow_html=True,
            )
        with top_r:
            csv_bytes = df.to_csv(index=False).encode("utf-8")
            st.download_button(
                "Download CSV",
                data=csv_bytes,
                file_name=f"overdue_report_{as_of.isoformat()}.csv",
                mime="text/csv",
                icon=":material/download:",
                width="stretch",
                disabled=df.empty,
            )

        if df.empty:
            st.markdown(
                '<div class="empty-state">No overdue books found for the selected date and filters.</div>',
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
                        "department",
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
                    "department": "Department",
                    "issue_date": st.column_config.DateColumn("Issue Date", format="DD-MM-YYYY"),
                    "borrowed_days": st.column_config.NumberColumn("Borrowed Days", format="%d"),
                    "overdue_days": st.column_config.NumberColumn("Overdue Days", format="%d"),
                    "current_fine": st.column_config.NumberColumn("Current Fine", format="Rs. %d"),
                    "status": "Status",
                },
            )

    if not df.empty:
        c1, c2 = st.columns(2)
        with c1:
            with st.container(border=True):
                st.markdown('<p class="section-title">Overdue Days by Book</p>', unsafe_allow_html=True)
                p = get_palette()
                fig1 = go.Figure(
                    data=[
                        go.Bar(
                            x=df["title"],
                            y=df["overdue_days"],
                            marker_color=p["chart_danger"],
                            text=df["overdue_days"],
                            textposition="outside",
                            hovertemplate="<b>%{x}</b><br>Overdue Days: %{y}<extra></extra>",
                        )
                    ]
                )
                fig1.update_layout(
                    height=290,
                    margin=dict(l=10, r=10, t=15, b=10),
                    yaxis=dict(title="Days"),
                    xaxis=dict(title=None),
                )
                fig1 = apply_plotly_theme(fig1)
                st.plotly_chart(fig1, width="stretch", config={"displayModeBar": False})

        with c2:
            with st.container(border=True):
                st.markdown('<p class="section-title">Accrued Fine by Member</p>', unsafe_allow_html=True)
                p = get_palette()
                by_member = df.groupby("member_name", as_index=False)["current_fine"].sum()
                fig2 = go.Figure(
                    data=[
                        go.Bar(
                            x=by_member["member_name"],
                            y=by_member["current_fine"],
                            marker_color=p["chart_primary"],
                            text=by_member["current_fine"].apply(lambda v: f"Rs. {int(v)}"),
                            textposition="outside",
                            hovertemplate="<b>%{x}</b><br>Fine: Rs. %{y}<extra></extra>",
                        )
                    ]
                )
                fig2.update_layout(
                    height=290,
                    margin=dict(l=10, r=10, t=15, b=10),
                    yaxis=dict(title="Fine (Rs.)"),
                    xaxis=dict(title=None),
                )
                fig2 = apply_plotly_theme(fig2)
                st.plotly_chart(fig2, width="stretch", config={"displayModeBar": False})


if __name__ == "__main__":
    render_overdue_report_page()
