"""Issue and Return (Circulation) Management page backed by MySQL."""

from datetime import date

import streamlit as st

from database.connection import DatabaseError, test_connection
from services.book_service import list_books_basic
from services.issue_service import (
    MAX_ACTIVE_LOANS,
    get_active_issues_df,
    get_active_issues_list,
    get_circulation_summary,
    get_issue_history_df,
    get_returned_issues_df,
    issue_book,
    preview_fine,
    return_book,
)
from services.member_service import list_members_basic


def _render_kpi_card(label: str, value: int, meta: str, accent_class: str, alert: bool = False) -> None:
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


def _book_label(book: dict) -> str:
    return f"{book['book_id']} — {book['title']} ({book['available_copies']} avail.)"


def _member_label(member: dict) -> str:
    return f"{member['member_id']} — {member['name']} ({member['active_loans']}/{MAX_ACTIVE_LOANS} active)"


def _active_issue_label(issue: dict) -> str:
    return (
        f"#{issue['issue_id']} | {issue['book_id']} — {issue['title']} "
        f"| {issue['member_id']} — {issue['member_name']} (Issued {issue['issue_date']})"
    )


def render_circulation_page() -> None:
    """Render Issue & Return Management interface."""
    header_col, action_col = st.columns([5, 1], vertical_alignment="center")
    with header_col:
        st.markdown(
            """
            <h1 class="page-title">Issue &amp; Return</h1>
            <p class="page-subtitle">Manage book lending, returns, concurrency-safe transactions, and overdue fines.</p>
            """,
            unsafe_allow_html=True,
        )
    with action_col:
        if st.button("Refresh", icon=":material/refresh:", width="stretch", type="primary"):
            st.cache_data.clear()
            st.rerun()

    flash_msg = st.session_state.pop("circulation_flash", None)
    if flash_msg:
        st.success(flash_msg)

    status = test_connection()
    if not status["connected"]:
        st.error(f"Database connection unavailable: {status['error']}")
        st.stop()

    try:
        summary = get_circulation_summary()
        books_list = list_books_basic()
        members_list = list_members_basic()
        active_issues = get_active_issues_list()
    except DatabaseError as exc:
        st.error(f"Unable to load circulation data from MySQL: {exc}")
        st.stop()

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        _render_kpi_card("Active Issues", summary["active_issues"], "Currently borrowed", "kpi-accent-indigo")
    with c2:
        _render_kpi_card("Overdue Issues", summary["overdue_issues"], "Borrowed > 14 days", "kpi-accent-red", alert=True)
    with c3:
        _render_kpi_card("Returned Books", summary["returned_issues"], "Completed loans", "kpi-accent-green")
    with c4:
        _render_kpi_card("Total Records", summary["total_issues"], "All-time issues", "kpi-accent-blue")

    st.markdown("<div style='height: 1rem;'></div>", unsafe_allow_html=True)

    tab_issue, tab_return, tab_active, tab_history, tab_returned = st.tabs(
        [
            ":material/outbound: Issue Book",
            ":material/assignment_return: Return Book",
            ":material/pending_actions: Active Issues",
            ":material/history: Issue History",
            ":material/assignment_turned_in: Return History",
        ]
    )

    # 1. ISSUE BOOK
    with tab_issue:
        with st.container(border=True):
            st.markdown('<p class="section-title">Issue a Book</p>', unsafe_allow_html=True)
            st.markdown(
                '<p class="section-subtitle">Executes atomically with row-level locks. Maximum 3 active loans per member.</p>',
                unsafe_allow_html=True,
            )
            if not books_list or not members_list:
                st.info("Both books and members are required before issuing a book.")
            else:
                book_map = {_book_label(b): b for b in books_list}
                member_map = {_member_label(m): m for m in members_list}

                col_b, col_m = st.columns(2)
                with col_b:
                    sel_book_label = st.selectbox("Select Book", list(book_map.keys()), key="issue_book_select")
                    sel_book = book_map[sel_book_label]
                with col_m:
                    sel_member_label = st.selectbox("Select Member", list(member_map.keys()), key="issue_member_select")
                    sel_member = member_map[sel_member_label]

                sel_issue_date = st.date_input("Issue Date", value=date.today(), key="issue_date_input")

                m1, m2, m3 = st.columns(3)
                m1.metric("Available Copies", int(sel_book["available_copies"]))
                m2.metric("Member Active Loans", f"{int(sel_member['active_loans'])} / {MAX_ACTIVE_LOANS}")
                m3.metric("Issue Date", sel_issue_date.strftime("%d-%m-%Y"))

                can_issue = (
                    int(sel_book["available_copies"]) > 0
                    and int(sel_member["active_loans"]) < MAX_ACTIVE_LOANS
                )

                if int(sel_book["available_copies"]) <= 0:
                    st.error("Cannot issue: no copies of this book are currently available.")
                if int(sel_member["active_loans"]) >= MAX_ACTIVE_LOANS:
                    st.error(f"Cannot issue: this member already has {MAX_ACTIVE_LOANS} active loans.")

                confirm_issue = st.checkbox(
                    f"Confirm issuing **{sel_book['title']}** to **{sel_member['name']}**.",
                    key="confirm_issue_cb",
                    disabled=not can_issue,
                )
                if st.button(
                    "Confirm & Issue Book",
                    icon=":material/outbound:",
                    type="primary",
                    disabled=(not can_issue or not confirm_issue),
                ):
                    try:
                        res = issue_book(sel_book["book_id"], sel_member["member_id"], sel_issue_date)
                        st.session_state["circulation_flash"] = (
                            f"Issued **{res['book_id']} — {res['book_title']}** to "
                            f"**{res['member_id']} — {res['member_name']}** "
                            f"(Issue `#{res['issue_id']}`, Date `{res['issue_date'].strftime('%d-%m-%Y')}`)."
                        )
                        st.rerun()
                    except (ValueError, DatabaseError) as exc:
                        st.error(str(exc))

    # 2. RETURN BOOK
    with tab_return:
        with st.container(border=True):
            st.markdown('<p class="section-title">Return a Book</p>', unsafe_allow_html=True)
            st.markdown(
                '<p class="section-subtitle">Fine rule: Rs. 0 up to 14 days, then Rs. 2 per additional overdue day.</p>',
                unsafe_allow_html=True,
            )
            if not active_issues:
                st.markdown(
                    '<div class="empty-state">There are currently no active borrowed books to return.</div>',
                    unsafe_allow_html=True,
                )
            else:
                issue_map = {_active_issue_label(item): item for item in active_issues}
                sel_issue_label = st.selectbox(
                    "Select Active Issue",
                    list(issue_map.keys()),
                    key="return_issue_select",
                )
                sel_issue = issue_map[sel_issue_label]

                r1, r2, r3 = st.columns(3)
                r1.text_input("Book ID", value=f"{sel_issue['book_id']} — {sel_issue['title']}", disabled=True)
                r2.text_input("Member ID", value=f"{sel_issue['member_id']} — {sel_issue['member_name']}", disabled=True)
                r3.text_input("Issue Date", value=sel_issue["issue_date"].strftime("%d-%m-%Y"), disabled=True)

                sel_return_date = st.date_input(
                    "Return Date",
                    value=date.today(),
                    key="return_date_input",
                )

                # Live fine preview
                fine_valid = True
                try:
                    preview = preview_fine(sel_issue["issue_date"], sel_return_date)
                    p1, p2, p3 = st.columns(3)
                    p1.metric("Borrowed Days", preview["borrowed_days"])
                    p2.metric("Overdue Days", preview["overdue_days"])
                    p3.metric("Fine Preview", f"Rs. {preview['fine']}")
                except ValueError as exc:
                    fine_valid = False
                    st.error(str(exc))

                confirm_return = st.checkbox(
                    f"Confirm returning Issue **#{sel_issue['issue_id']}** ({sel_issue['book_id']}).",
                    key="confirm_return_cb",
                    disabled=not fine_valid,
                )
                if st.button(
                    "Confirm & Return Book",
                    icon=":material/assignment_return:",
                    type="primary",
                    disabled=(not fine_valid or not confirm_return),
                ):
                    try:
                        res = return_book(int(sel_issue["issue_id"]), sel_return_date)
                        st.session_state["circulation_flash"] = (
                            f"Returned **{res['book_id']} — {res['book_title']}** "
                            f"(Issue `#{res['issue_id']}`, Fine: **Rs. {res['fine']}**)."
                        )
                        st.rerun()
                    except (ValueError, DatabaseError) as exc:
                        st.error(str(exc))

    # 3. ACTIVE ISSUES
    with tab_active:
        with st.container(border=True):
            st.markdown('<p class="section-title">Currently Active Issues</p>', unsafe_allow_html=True)
            active_df = get_active_issues_df()
            if active_df.empty:
                st.markdown(
                    '<div class="empty-state">No currently active issues found.</div>',
                    unsafe_allow_html=True,
                )
            else:
                st.dataframe(
                    active_df,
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
                        "estimated_fine": st.column_config.NumberColumn("Accrued Fine (Rs.)", format="Rs. %d"),
                    },
                )

    # 4. ISSUE HISTORY
    with tab_history:
        with st.container(border=True):
            st.markdown('<p class="section-title">Issue History</p>', unsafe_allow_html=True)
            hist_filter = st.radio(
                "Filter Status",
                ["All", "Active", "Returned"],
                horizontal=True,
                key="history_status_filter",
            )
            hist_df = get_issue_history_df(status_filter=hist_filter)
            if hist_df.empty:
                st.markdown(
                    '<div class="empty-state">No issue records match the selected filter.</div>',
                    unsafe_allow_html=True,
                )
            else:
                st.dataframe(
                    hist_df,
                    width="stretch",
                    hide_index=True,
                    column_config={
                        "issue_id": st.column_config.NumberColumn("Issue ID", format="%d"),
                        "book_id": "Book ID",
                        "title": "Book Title",
                        "member_id": "Member ID",
                        "member_name": "Member Name",
                        "issue_date": st.column_config.DateColumn("Issue Date", format="DD-MM-YYYY"),
                        "return_date": st.column_config.DateColumn("Return Date", format="DD-MM-YYYY"),
                        "status": "Status",
                    },
                )

    # 5. RETURN HISTORY
    with tab_returned:
        with st.container(border=True):
            st.markdown('<p class="section-title">Return History</p>', unsafe_allow_html=True)
            ret_df = get_returned_issues_df()
            if ret_df.empty:
                st.markdown(
                    '<div class="empty-state">No returned books found in history.</div>',
                    unsafe_allow_html=True,
                )
            else:
                st.dataframe(
                    ret_df,
                    width="stretch",
                    hide_index=True,
                    column_config={
                        "issue_id": st.column_config.NumberColumn("Issue ID", format="%d"),
                        "book_id": "Book ID",
                        "title": "Book Title",
                        "member_id": "Member ID",
                        "member_name": "Member Name",
                        "issue_date": st.column_config.DateColumn("Issue Date", format="DD-MM-YYYY"),
                        "return_date": st.column_config.DateColumn("Return Date", format="DD-MM-YYYY"),
                        "borrowed_days": st.column_config.NumberColumn("Borrowed Days", format="%d"),
                        "overdue_days": st.column_config.NumberColumn("Overdue Days", format="%d"),
                        "fine": st.column_config.NumberColumn("Fine (Rs.)", format="Rs. %d"),
                    },
                )


if __name__ == "__main__":
    render_circulation_page()
