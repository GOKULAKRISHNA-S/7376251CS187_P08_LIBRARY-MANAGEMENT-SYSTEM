"""Member Management page backed directly by MySQL members table."""

import streamlit as st

from database.connection import DatabaseError, test_connection
from services.member_service import (
    MAX_DEPARTMENT_LEN,
    MAX_MEMBER_ID_LEN,
    MAX_NAME_LEN,
    add_member,
    delete_member,
    get_departments,
    get_member_issue_count,
    get_member_summary,
    get_members,
    list_members_basic,
    update_member,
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


def _member_label(member: dict) -> str:
    return f"{member['member_id']} — {member['name']} ({member['department']})"


@st.dialog("Confirm Member Deletion")
def _confirm_delete_dialog(member: dict) -> None:
    st.warning(
        f"You are about to permanently delete member **{member['member_id']} — {member['name']}** "
        f"from department **{member['department']}**. This action cannot be undone."
    )
    c1, c2 = st.columns(2)
    with c1:
        if st.button("Cancel", width="stretch"):
            st.rerun()
    with c2:
        if st.button("Yes, Delete", type="primary", width="stretch"):
            try:
                deleted = delete_member(member["member_id"])
                st.session_state["member_flash"] = (
                    f"Deleted member **{deleted['member_id']} — {deleted['name']}** successfully."
                )
                st.rerun()
            except (ValueError, DatabaseError) as exc:
                st.error(str(exc))


def render_members_page() -> None:
    """Render complete Member Management interface."""
    header_col, action_col = st.columns([5, 1], vertical_alignment="center")
    with header_col:
        st.markdown(
            """
            <h1 class="page-title">Member Management</h1>
            <p class="page-subtitle">Register library members, search profiles, update details, and monitor active loans.</p>
            """,
            unsafe_allow_html=True,
        )
    with action_col:
        if st.button("Refresh", icon=":material/refresh:", width="stretch", type="primary"):
            st.cache_data.clear()
            st.rerun()

    flash_msg = st.session_state.pop("member_flash", None)
    if flash_msg:
        st.success(flash_msg)

    status = test_connection()
    if not status["connected"]:
        st.error(f"Database connection unavailable: {status['error']}")
        st.stop()

    try:
        summary = get_member_summary()
        departments = get_departments()
        members_list = list_members_basic()
    except DatabaseError as exc:
        st.error(f"Unable to load members from MySQL: {exc}")
        st.stop()

    # Summary KPI cards
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        _render_kpi_card("Registered Members", summary["total_members"], "Total member accounts", "kpi-accent-blue")
    with c2:
        _render_kpi_card("Departments", summary["total_departments"], "Distinct departments", "kpi-accent-slate")
    with c3:
        _render_kpi_card("Active Borrowers", summary["members_with_active_loans"], "Members with open loans", "kpi-accent-green")
    with c4:
        _render_kpi_card("Active Loans", summary["total_active_loans"], "Max 3 per member", "kpi-accent-indigo")

    st.markdown("<div style='height: 1rem;'></div>", unsafe_allow_html=True)

    tab_view, tab_add, tab_edit, tab_delete = st.tabs(
        [
            ":material/groups: View & Search",
            ":material/person_add: Register Member",
            ":material/edit: Edit Member",
            ":material/person_remove: Delete Member",
        ]
    )

    # 1. VIEW & SEARCH
    with tab_view:
        with st.container(border=True):
            f1, f2 = st.columns([3, 1.5])
            with f1:
                search_term = st.text_input(
                    "Search by Member ID or Name",
                    placeholder="Type a member ID or name...",
                )
            with f2:
                dept_filter = st.selectbox("Department", ["All"] + departments)

            try:
                members_df = get_members(search=search_term, department_filter=dept_filter)
            except DatabaseError as exc:
                st.error(f"Search failed: {exc}")
                members_df = None

            if members_df is not None:
                if members_df.empty:
                    st.markdown(
                        '<div class="empty-state">No members match your current search or filter criteria.</div>',
                        unsafe_allow_html=True,
                    )
                else:
                    st.caption(f"Showing **{len(members_df)}** registered member(s).")
                    st.dataframe(
                        members_df,
                        width="stretch",
                        hide_index=True,
                        column_config={
                            "member_id": "Member ID",
                            "name": "Member Name",
                            "department": "Department",
                            "active_loans": st.column_config.NumberColumn("Active Loans", format="%d"),
                        },
                    )

    # 2. REGISTER MEMBER
    with tab_add:
        with st.container(border=True):
            st.markdown('<p class="section-title">Register New Member</p>', unsafe_allow_html=True)
            st.markdown(
                '<p class="section-subtitle">All fields are required. Member IDs must be unique.</p>',
                unsafe_allow_html=True,
            )
            with st.form("add_member_form", clear_on_submit=True):
                a1, a2 = st.columns(2)
                with a1:
                    new_id = st.text_input("Member ID *", max_chars=MAX_MEMBER_ID_LEN, placeholder="e.g., M111")
                    new_dept = st.text_input("Department *", max_chars=MAX_DEPARTMENT_LEN, placeholder="e.g., CSE")
                with a2:
                    new_name = st.text_input("Member Name *", max_chars=MAX_NAME_LEN, placeholder="e.g., Priya Sharma")

                submitted = st.form_submit_button("Register Member", icon=":material/person_add:", type="primary")
                if submitted:
                    try:
                        created = add_member(new_id, new_name, new_dept)
                        st.session_state["member_flash"] = (
                            f"Registered member **{created['member_id']} — {created['name']}** ({created['department']})."
                        )
                        st.rerun()
                    except (ValueError, DatabaseError) as exc:
                        st.error(str(exc))

    # 3. EDIT MEMBER
    with tab_edit:
        with st.container(border=True):
            st.markdown('<p class="section-title">Edit Member Details</p>', unsafe_allow_html=True)
            if not members_list:
                st.info("No members available to edit.")
            else:
                member_map = {_member_label(m): m for m in members_list}
                selected_label = st.selectbox("Select Member", list(member_map.keys()), key="edit_member_select")
                selected = member_map[selected_label]

                m1, m2 = st.columns(2)
                m1.metric("Member ID", selected["member_id"])
                m2.metric("Active Loans", int(selected["active_loans"]))

                with st.form("edit_member_form"):
                    upd_name = st.text_input("Member Name *", value=selected["name"], max_chars=MAX_NAME_LEN)
                    upd_dept = st.text_input("Department *", value=selected["department"], max_chars=MAX_DEPARTMENT_LEN)

                    save_clicked = st.form_submit_button("Save Changes", icon=":material/save:", type="primary")
                    if save_clicked:
                        try:
                            updated = update_member(selected["member_id"], upd_name, upd_dept)
                            st.session_state["member_flash"] = (
                                f"Updated member **{updated['member_id']} — {updated['name']}** ({updated['department']})."
                            )
                            st.rerun()
                        except (ValueError, DatabaseError) as exc:
                            st.error(str(exc))

    # 4. DELETE MEMBER
    with tab_delete:
        with st.container(border=True):
            st.markdown('<p class="section-title">Delete Member</p>', unsafe_allow_html=True)
            st.markdown(
                '<p class="section-subtitle">Members with any borrowing history cannot be deleted.</p>',
                unsafe_allow_html=True,
            )
            if not members_list:
                st.info("No members available to delete.")
            else:
                member_map = {_member_label(m): m for m in members_list}
                selected_label = st.selectbox("Select Member to Delete", list(member_map.keys()), key="delete_member_select")
                selected = member_map[selected_label]

                issue_count = get_member_issue_count(selected["member_id"])
                active_loans = int(selected["active_loans"])
                can_delete = issue_count == 0

                d1, d2, d3 = st.columns(3)
                d1.metric("Issue History Records", issue_count)
                d2.metric("Active Loans", active_loans)
                d3.metric("Eligible for Deletion", "Yes" if can_delete else "No")

                if not can_delete:
                    st.error("Deletion blocked: this member has borrowing history in `issues`.")
                else:
                    if st.button("Delete Member", icon=":material/person_remove:", type="primary"):
                        _confirm_delete_dialog(selected)


if __name__ == "__main__":
    render_members_page()
