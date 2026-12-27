"""Book Management page backed directly by MySQL books table."""

import streamlit as st

from database.connection import DatabaseError, test_connection
from services.book_service import (
    MAX_AUTHOR_LEN,
    MAX_BOOK_ID_LEN,
    MAX_TITLE_LEN,
    SORT_COLUMNS,
    add_book,
    delete_book,
    get_book_issue_count,
    get_book_summary,
    get_books,
    increase_copies,
    list_books_basic,
    update_book,
)


def _render_kpi_card(label: str, value: int, meta: str, accent_class: str) -> None:
    st.markdown(
        f"""
        <div class="kpi-card {accent_class}">
            <div class="kpi-label">{label}</div>
            <div class="kpi-value">{value:,}</div>
            <div class="kpi-meta">{meta}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _book_label(book: dict) -> str:
    return f"{book['book_id']} — {book['title']} ({book['author']})"


@st.dialog("Confirm Book Deletion")
def _confirm_delete_book_dialog(book: dict) -> None:
    st.warning(
        f"You are about to permanently delete **{book['book_id']} — {book['title']}** "
        f"by **{book['author']}**. This action cannot be undone."
    )
    c1, c2 = st.columns(2)
    with c1:
        if st.button("Cancel", width="stretch"):
            st.rerun()
    with c2:
        if st.button("Yes, Delete", type="primary", width="stretch"):
            try:
                deleted = delete_book(book["book_id"])
                st.session_state["book_flash"] = (
                    f"Deleted **{deleted['book_id']} — {deleted['title']}** successfully."
                )
                st.rerun()
            except (ValueError, DatabaseError) as exc:
                st.error(str(exc))


def render_books_page() -> None:
    """Render complete Book Management interface."""
    header_col, action_col = st.columns([5, 1], vertical_alignment="center")
    with header_col:
        st.markdown(
            """
            <h1 class="page-title">Book Management</h1>
            <p class="page-subtitle">View, search, add, update, restock, and manage library inventory.</p>
            """,
            unsafe_allow_html=True,
        )
    with action_col:
        if st.button("Refresh", icon=":material/refresh:", width="stretch", type="primary"):
            st.cache_data.clear()
            st.rerun()

    flash_msg = st.session_state.pop("book_flash", None)
    if flash_msg:
        st.success(flash_msg)

    status = test_connection()
    if not status["connected"]:
        st.error(f"Database connection unavailable: {status['error']}")
        st.stop()

    try:
        summary = get_book_summary()
        books_list = list_books_basic()
    except DatabaseError as exc:
        st.error(f"Unable to load books from MySQL: {exc}")
        st.stop()

    # Summary KPI cards
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        _render_kpi_card("Book Titles", summary["total_titles"], "Distinct catalog entries", "kpi-accent-blue")
    with c2:
        _render_kpi_card("Total Copies", summary["total_copies"], "Sum of total_copies", "kpi-accent-slate")
    with c3:
        _render_kpi_card("Available Copies", summary["available_copies"], "Ready to issue", "kpi-accent-green")
    with c4:
        _render_kpi_card("Borrowed Copies", summary["borrowed_copies"], "Total minus available", "kpi-accent-indigo")

    st.markdown("<div style='height: 1rem;'></div>", unsafe_allow_html=True)

    tab_view, tab_add, tab_update, tab_restock, tab_delete = st.tabs(
        [
            ":material/menu_book: View & Search",
            ":material/add_circle: Add Book",
            ":material/edit: Update Book",
            ":material/library_add: Increase Copies",
            ":material/delete: Delete Book",
        ]
    )

    # 1. VIEW & SEARCH
    with tab_view:
        with st.container(border=True):
            f1, f2, f3, f4 = st.columns([3, 1.5, 1.5, 1.1])
            with f1:
                search_term = st.text_input(
                    "Search by Title or Author",
                    placeholder="Type part of a title or author name...",
                    label_visibility="visible",
                )
            with f2:
                availability_filter = st.selectbox(
                    "Availability",
                    ["All", "Available", "Has Borrowed", "Out of Stock"],
                )
            with f3:
                sort_by = st.selectbox("Sort By", list(SORT_COLUMNS.keys()))
            with f4:
                sort_order = st.selectbox("Order", ["Ascending", "Descending"])

            try:
                books_df = get_books(
                    search=search_term,
                    availability_filter=availability_filter,
                    sort_by=sort_by,
                    ascending=(sort_order == "Ascending"),
                )
            except DatabaseError as exc:
                st.error(f"Search failed: {exc}")
                books_df = None

            if books_df is not None:
                if books_df.empty:
                    st.markdown(
                        '<div class="empty-state">No books match your current search or filter criteria.</div>',
                        unsafe_allow_html=True,
                    )
                else:
                    st.caption(f"Showing **{len(books_df)}** book title(s).")
                    st.dataframe(
                        books_df,
                        width="stretch",
                        hide_index=True,
                        column_config={
                            "book_id": "Book ID",
                            "title": "Title",
                            "author": "Author",
                            "total_copies": st.column_config.NumberColumn("Total Copies", format="%d"),
                            "available_copies": st.column_config.NumberColumn("Available Copies", format="%d"),
                            "borrowed_copies": st.column_config.NumberColumn("Borrowed Copies", format="%d"),
                        },
                    )

    # 2. ADD BOOK
    with tab_add:
        with st.container(border=True):
            st.markdown('<p class="section-title">Add New Book</p>', unsafe_allow_html=True)
            st.markdown(
                '<p class="section-subtitle">Available copies are automatically initialized equal to total copies.</p>',
                unsafe_allow_html=True,
            )
            with st.form("add_book_form", clear_on_submit=True):
                a1, a2 = st.columns(2)
                with a1:
                    new_id = st.text_input("Book ID *", max_chars=MAX_BOOK_ID_LEN, placeholder="e.g., BK112")
                    new_author = st.text_input("Author *", max_chars=MAX_AUTHOR_LEN, placeholder="e.g., Martin Fowler")
                with a2:
                    new_title = st.text_input("Title *", max_chars=MAX_TITLE_LEN, placeholder="e.g., Refactoring")
                    new_total = st.number_input("Total Copies *", min_value=1, value=1, step=1)

                submitted = st.form_submit_button("Add Book", icon=":material/add:", type="primary")
                if submitted:
                    try:
                        created = add_book(new_id, new_title, new_author, int(new_total))
                        st.session_state["book_flash"] = (
                            f"Book **{created['book_id']} — {created['title']}** added "
                            f"({created['total_copies']} copies available)."
                        )
                        st.rerun()
                    except (ValueError, DatabaseError) as exc:
                        st.error(str(exc))

    # 3. UPDATE BOOK
    with tab_update:
        with st.container(border=True):
            st.markdown('<p class="section-title">Update Book Details</p>', unsafe_allow_html=True)
            if not books_list:
                st.info("No books available to update.")
            else:
                book_map = {_book_label(b): b for b in books_list}
                selected_label = st.selectbox("Select Book", list(book_map.keys()), key="update_book_select")
                selected = book_map[selected_label]
                borrowed = int(selected["borrowed_copies"])

                m1, m2, m3 = st.columns(3)
                m1.metric("Total Copies", int(selected["total_copies"]))
                m2.metric("Available Copies", int(selected["available_copies"]))
                m3.metric("Borrowed Copies", borrowed)

                if borrowed > 0:
                    st.warning(
                        f"**{borrowed}** copy/copies are currently borrowed. "
                        "Title and Author can be updated, but manual availability changes are locked."
                    )

                with st.form("update_book_form"):
                    upd_title = st.text_input("Title *", value=selected["title"], max_chars=MAX_TITLE_LEN)
                    upd_author = st.text_input("Author *", value=selected["author"], max_chars=MAX_AUTHOR_LEN)
                    upd_available = st.number_input(
                        "Available Copies",
                        min_value=0,
                        max_value=int(selected["total_copies"]),
                        value=int(selected["available_copies"]),
                        step=1,
                        disabled=(borrowed > 0),
                        help="Manual edits are allowed only when no copies are currently borrowed.",
                    )

                    save_clicked = st.form_submit_button("Save Changes", icon=":material/save:", type="primary")
                    if save_clicked:
                        try:
                            target_avail = None if borrowed > 0 else int(upd_available)
                            updated = update_book(
                                selected["book_id"],
                                upd_title,
                                upd_author,
                                new_available_copies=target_avail,
                            )
                            st.session_state["book_flash"] = (
                                f"Updated **{updated['book_id']} — {updated['title']}** successfully."
                            )
                            st.rerun()
                        except (ValueError, DatabaseError) as exc:
                            st.error(str(exc))

    # 4. INCREASE COPIES
    with tab_restock:
        with st.container(border=True):
            st.markdown('<p class="section-title">Increase Book Copies</p>', unsafe_allow_html=True)
            st.markdown(
                '<p class="section-subtitle">Adds new stock to both total copies and available copies.</p>',
                unsafe_allow_html=True,
            )
            if not books_list:
                st.info("No books available to restock.")
            else:
                book_map = {_book_label(b): b for b in books_list}
                selected_label = st.selectbox("Select Book", list(book_map.keys()), key="restock_book_select")
                selected = book_map[selected_label]

                additional = st.number_input(
                    "Additional Copies to Add",
                    min_value=1,
                    value=1,
                    step=1,
                    key="restock_additional",
                )

                p1, p2 = st.columns(2)
                p1.metric(
                    "New Total Copies",
                    int(selected["total_copies"]) + int(additional),
                    delta=f"+{int(additional)}",
                )
                p2.metric(
                    "New Available Copies",
                    int(selected["available_copies"]) + int(additional),
                    delta=f"+{int(additional)}",
                )

                if st.button("Confirm & Increase Copies", icon=":material/library_add:", type="primary"):
                    try:
                        updated = increase_copies(selected["book_id"], int(additional))
                        st.session_state["book_flash"] = (
                            f"Added **{int(additional)}** copy/copies to **{updated['title']}**. "
                            f"New Total: **{updated['total_copies']}**, Available: **{updated['available_copies']}**."
                        )
                        st.rerun()
                    except (ValueError, DatabaseError) as exc:
                        st.error(str(exc))

    # 5. DELETE BOOK
    with tab_delete:
        with st.container(border=True):
            st.markdown('<p class="section-title">Delete Book</p>', unsafe_allow_html=True)
            st.markdown(
                '<p class="section-subtitle">Books with borrowing history or currently issued copies cannot be deleted.</p>',
                unsafe_allow_html=True,
            )
            if not books_list:
                st.info("No books available to delete.")
            else:
                book_map = {_book_label(b): b for b in books_list}
                selected_label = st.selectbox("Select Book to Delete", list(book_map.keys()), key="delete_book_select")
                selected = book_map[selected_label]

                issue_count = get_book_issue_count(selected["book_id"])
                borrowed = int(selected["borrowed_copies"])
                can_delete = (issue_count == 0 and borrowed == 0)

                d1, d2, d3 = st.columns(3)
                d1.metric("Issue History Records", issue_count)
                d2.metric("Currently Borrowed", borrowed)
                d3.metric("Eligible for Deletion", "Yes" if can_delete else "No")

                if issue_count > 0:
                    st.error("Deletion blocked: this book has borrowing history in `issues`.")
                elif borrowed > 0:
                    st.error("Deletion blocked: some copies of this book are currently borrowed.")
                else:
                    if st.button("Delete Book", icon=":material/delete:", type="primary"):
                        _confirm_delete_book_dialog(selected)


if __name__ == "__main__":
    render_books_page()
