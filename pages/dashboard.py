"""Main Library Management Dashboard backed by live MySQL aggregations."""

from datetime import datetime
from typing import Optional

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from database.connection import DatabaseError, test_connection
from services.report_service import (
    get_book_availability_data,
    get_circulation_overview,
    get_dashboard_kpis,
    get_department_distribution,
    get_popular_books,
    get_recent_activity,
)
from utils.theme import apply_plotly_theme, get_palette


def _render_kpi_card(
    label: str,
    value: int,
    meta: str,
    accent_class: str,
    alert: bool = False,
) -> None:
    val_class = "kpi-value kpi-value-alert" if (alert and value > 0) else "kpi-value"
    st.markdown(
        f"""
        <div class="kpi-card {accent_class}">
            <div class="kpi-label">{label}</div>
            <div class="{val_class}">{value:,}</div>
            <div class="kpi-meta">{meta}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _empty_state(message: str) -> None:
    st.markdown(f'<div class="empty-state">{message}</div>', unsafe_allow_html=True)


def build_availability_chart(df: pd.DataFrame) -> Optional[go.Figure]:
    """Create donut chart for Available vs Borrowed copies."""
    if df.empty or int(df["Copies"].sum()) == 0:
        return None
    p = get_palette()
    fig = go.Figure(
        data=[
            go.Pie(
                labels=df["Status"],
                values=df["Copies"],
                hole=0.58,
                marker=dict(colors=[p["chart_avail"], p["chart_borrowed"]]),
                textinfo="value+percent",
                hovertemplate="<b>%{label}</b><br>Copies: %{value}<br>Share: %{percent}<extra></extra>",
            )
        ]
    )
    fig.update_layout(
        margin=dict(l=10, r=10, t=10, b=10),
        height=290,
        legend=dict(orientation="h", yanchor="bottom", y=-0.08, xanchor="center", x=0.5),
    )
    return apply_plotly_theme(fig)


def build_circulation_chart(df: pd.DataFrame) -> Optional[go.Figure]:
    """Create grouped bar chart for monthly issued vs returned books."""
    if df.empty:
        return None
    p = get_palette()
    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            name="Issued",
            x=df["Month"],
            y=df["Issued"],
            marker_color=p["chart_primary"],
            hovertemplate="<b>%{x}</b><br>Issued: %{y}<extra></extra>",
        )
    )
    fig.add_trace(
        go.Bar(
            name="Returned",
            x=df["Month"],
            y=df["Returned"],
            marker_color=p["chart_secondary"],
            hovertemplate="<b>%{x}</b><br>Returned: %{y}<extra></extra>",
        )
    )
    fig.update_layout(
        barmode="group",
        margin=dict(l=10, r=10, t=10, b=10),
        height=290,
        xaxis=dict(title=None, type="category"),
        yaxis=dict(title="Books", dtick=1),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
    )
    return apply_plotly_theme(fig)


def build_popular_books_chart(df: pd.DataFrame) -> Optional[go.Figure]:
    """Create horizontal bar chart for top 5 most-issued books."""
    if df.empty:
        return None
    p = get_palette()
    ordered = df.sort_values("Issues", ascending=True)
    fig = go.Figure(
        data=[
            go.Bar(
                x=ordered["Issues"],
                y=ordered["Title"],
                orientation="h",
                marker_color=p["chart_primary"],
                text=ordered["Issues"],
                textposition="outside",
                hovertemplate="<b>%{y}</b><br>Total Issues: %{x}<extra></extra>",
            )
        ]
    )
    fig.update_layout(
        margin=dict(l=10, r=30, t=10, b=10),
        height=290,
        xaxis=dict(title="Times Issued", dtick=1),
        yaxis=dict(title=None),
    )
    return apply_plotly_theme(fig)


def build_department_chart(df: pd.DataFrame) -> Optional[go.Figure]:
    """Create vertical bar chart for registered members by department."""
    if df.empty:
        return None
    p = get_palette()
    fig = go.Figure(
        data=[
            go.Bar(
                x=df["Department"],
                y=df["Members"],
                marker_color=p["chart_primary"],
                text=df["Members"],
                textposition="outside",
                hovertemplate="<b>%{x}</b><br>Members: %{y}<extra></extra>",
            )
        ]
    )
    fig.update_layout(
        margin=dict(l=10, r=10, t=20, b=10),
        height=290,
        xaxis=dict(title=None),
        yaxis=dict(title="Members", dtick=1),
    )
    return apply_plotly_theme(fig)


def render_dashboard() -> None:
    """Render the live Library Management Dashboard."""
    # Header row with refresh button
    header_col, action_col = st.columns([4.4, 1.6], vertical_alignment="center")
    with header_col:
        st.markdown(
            """
            <h1 class="page-title">Library Management System</h1>
            <p class="page-subtitle">Overview of your library operations.</p>
            """,
            unsafe_allow_html=True,
        )
    with action_col:
        if st.button("Refresh Dashboard", icon=":material/refresh:", width="stretch", type="primary"):
            st.cache_data.clear()
            st.rerun()

    status = test_connection()
    if not status["connected"]:
        st.error(f"Database connection unavailable: {status['error']}")
        st.stop()

    try:
        kpis = get_dashboard_kpis()
        availability_df = get_book_availability_data()
        circulation_df = get_circulation_overview()
        popular_df = get_popular_books(limit=5)
        department_df = get_department_distribution()
        activity_df = get_recent_activity(limit=10)
    except DatabaseError as exc:
        st.error(f"Unable to load dashboard data from MySQL: {exc}")
        st.stop()

    # KPI Row 1 & Row 2 (responsive 3-column grid on desktop)
    row1 = st.columns(3)
    with row1[0]:
        _render_kpi_card("Total Books", kpis["total_books"], "Sum of total copies", "kpi-accent-blue")
    with row1[1]:
        _render_kpi_card("Available Copies", kpis["available_copies"], "Ready to be issued", "kpi-accent-green")
    with row1[2]:
        _render_kpi_card("Currently Borrowed", kpis["currently_borrowed"], "Active unreturned loans", "kpi-accent-indigo")

    st.markdown("<div style='height: 0.9rem;'></div>", unsafe_allow_html=True)

    row2 = st.columns(3)
    with row2[0]:
        _render_kpi_card("Registered Members", kpis["total_members"], "Total library members", "kpi-accent-slate")
    with row2[1]:
        _render_kpi_card("Total Issue Records", kpis["total_issue_records"], "All-time issue history", "kpi-accent-sky")
    with row2[2]:
        _render_kpi_card(
            "Overdue Books",
            kpis["overdue_books"],
            "Borrowed > 14 days",
            "kpi-accent-red",
            alert=True,
        )

    st.markdown("<div style='height: 1.25rem;'></div>", unsafe_allow_html=True)

    # Charts Row 1: Book Availability | Circulation Overview
    c1, c2 = st.columns(2)
    with c1:
        with st.container(border=True):
            st.markdown(
                '<p class="section-title">Book Availability</p>'
                '<p class="section-subtitle">Available vs. currently borrowed copies</p>',
                unsafe_allow_html=True,
            )
            fig = build_availability_chart(availability_df)
            if fig is not None:
                st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
            else:
                _empty_state("No book inventory records found in the database.")

    with c2:
        with st.container(border=True):
            st.markdown(
                '<p class="section-title">Circulation Overview</p>'
                '<p class="section-subtitle">Monthly issued and returned books</p>',
                unsafe_allow_html=True,
            )
            fig = build_circulation_chart(circulation_df)
            if fig is not None:
                st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
            else:
                _empty_state("No issue or return history available yet.")

    # Charts Row 2: Popular Books | Department Distribution
    c3, c4 = st.columns(2)
    with c3:
        with st.container(border=True):
            st.markdown(
                '<p class="section-title">Popular Books</p>'
                '<p class="section-subtitle">Top 5 most-issued books from issue history</p>',
                unsafe_allow_html=True,
            )
            fig = build_popular_books_chart(popular_df)
            if fig is not None:
                st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
            else:
                _empty_state("No borrowing history yet to rank popular books.")

    with c4:
        with st.container(border=True):
            st.markdown(
                '<p class="section-title">Department Distribution</p>'
                '<p class="section-subtitle">Registered members grouped by department</p>',
                unsafe_allow_html=True,
            )
            fig = build_department_chart(department_df)
            if fig is not None:
                st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
            else:
                _empty_state("No member records found in the database.")

    # Recent Activity Table
    with st.container(border=True):
        st.markdown(
            '<p class="section-title">Recent Activity</p>'
            '<p class="section-subtitle">Latest issue and return transactions from MySQL</p>',
            unsafe_allow_html=True,
        )
        if activity_df.empty:
            _empty_state("No recent issue or return records found.")
        else:
            st.dataframe(
                activity_df,
                width="stretch",
                hide_index=True,
                column_config={
                    "IssueID": st.column_config.NumberColumn("Issue ID", format="%d"),
                    "BookID": "Book ID",
                    "Title": "Book Title",
                    "MemberID": "Member ID",
                    "Member": "Member Name",
                    "IssueDate": st.column_config.DateColumn("Issue Date", format="DD-MM-YYYY"),
                    "ReturnDate": st.column_config.DateColumn("Return Date", format="DD-MM-YYYY"),
                    "Status": "Status",
                },
            )

    st.caption(f"Live data loaded from MySQL (`library_db`) at {datetime.now().strftime('%H:%M:%S')}.")


if __name__ == "__main__":
    render_dashboard()
