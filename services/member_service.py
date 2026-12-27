"""Member management business logic backed by MySQL library_db."""

from typing import Any, Dict, List, Optional

import pandas as pd

from database.queries import fetch_all, fetch_dataframe, fetch_one, transaction

MAX_MEMBER_ID_LEN = 10
MAX_NAME_LEN = 100
MAX_DEPARTMENT_LEN = 50


def get_member_summary() -> Dict[str, int]:
    """Return aggregated member statistics computed in SQL."""
    members_row = fetch_one(
        """
        SELECT
            COUNT(*) AS total_members,
            COUNT(DISTINCT department) AS total_departments
        FROM members
        """
    ) or {}

    loans_row = fetch_one(
        """
        SELECT
            COUNT(DISTINCT member_id) AS members_with_active_loans,
            COUNT(*) AS total_active_loans
        FROM issues
        WHERE return_date IS NULL
        """
    ) or {}

    return {
        "total_members": int(members_row.get("total_members", 0)),
        "total_departments": int(members_row.get("total_departments", 0)),
        "members_with_active_loans": int(loans_row.get("members_with_active_loans", 0)),
        "total_active_loans": int(loans_row.get("total_active_loans", 0)),
    }


def get_departments() -> List[str]:
    """Return distinct departments ordered alphabetically."""
    rows = fetch_all("SELECT DISTINCT department FROM members ORDER BY department ASC")
    return [row["department"] for row in rows if row.get("department")]


def get_members(
    search: str = "",
    department_filter: str = "All",
) -> pd.DataFrame:
    """Fetch members with active loan counts, optional search, and department filter."""
    clauses: List[str] = []
    params: List[Any] = []

    term = search.strip()
    if term:
        pattern = f"%{term}%"
        clauses.append("(LOWER(m.member_id) LIKE LOWER(%s) OR LOWER(m.name) LIKE LOWER(%s))")
        params.extend([pattern, pattern])

    if department_filter and department_filter != "All":
        clauses.append("m.department = %s")
        params.append(department_filter)

    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""

    query = f"""
        SELECT
            m.member_id,
            m.name,
            m.department,
            CAST(COALESCE(SUM(CASE WHEN i.issue_id IS NOT NULL AND i.return_date IS NULL THEN 1 ELSE 0 END), 0) AS UNSIGNED) AS active_loans
        FROM members m
        LEFT JOIN issues i ON m.member_id = i.member_id
        {where_sql}
        GROUP BY m.member_id, m.name, m.department
        ORDER BY m.member_id ASC
    """
    return fetch_dataframe(query, params)


def list_members_basic() -> List[Dict[str, Any]]:
    """Return all members with active loan counts for selection widgets."""
    return fetch_all(
        """
        SELECT
            m.member_id,
            m.name,
            m.department,
            CAST(COALESCE(SUM(CASE WHEN i.issue_id IS NOT NULL AND i.return_date IS NULL THEN 1 ELSE 0 END), 0) AS UNSIGNED) AS active_loans
        FROM members m
        LEFT JOIN issues i ON m.member_id = i.member_id
        GROUP BY m.member_id, m.name, m.department
        ORDER BY m.member_id ASC
        """
    )


def get_member_by_id(member_id: str) -> Optional[Dict[str, Any]]:
    """Return a single member record with active loan count, or None."""
    clean_id = member_id.strip()
    if not clean_id:
        return None
    return fetch_one(
        """
        SELECT
            m.member_id,
            m.name,
            m.department,
            CAST(COALESCE(SUM(CASE WHEN i.issue_id IS NOT NULL AND i.return_date IS NULL THEN 1 ELSE 0 END), 0) AS UNSIGNED) AS active_loans
        FROM members m
        LEFT JOIN issues i ON m.member_id = i.member_id
        WHERE m.member_id = %s
        GROUP BY m.member_id, m.name, m.department
        """,
        (clean_id,),
    )


def get_member_issue_count(member_id: str) -> int:
    """Return total historical issue records referencing this member."""
    row = fetch_one(
        "SELECT COUNT(*) AS total FROM issues WHERE member_id = %s",
        (member_id.strip(),),
    ) or {}
    return int(row.get("total", 0))


def add_member(member_id: str, name: str, department: str) -> Dict[str, Any]:
    """Register a new library member inside a transaction."""
    clean_id = member_id.strip()
    clean_name = name.strip()
    clean_dept = department.strip()

    if not clean_id or not clean_name or not clean_dept:
        raise ValueError("Member ID, Name, and Department are all required.")
    if len(clean_id) > MAX_MEMBER_ID_LEN:
        raise ValueError(f"Member ID must be at most {MAX_MEMBER_ID_LEN} characters.")
    if len(clean_name) > MAX_NAME_LEN:
        raise ValueError(f"Name must be at most {MAX_NAME_LEN} characters.")
    if len(clean_dept) > MAX_DEPARTMENT_LEN:
        raise ValueError(f"Department must be at most {MAX_DEPARTMENT_LEN} characters.")

    with transaction() as (_conn, cursor):
        cursor.execute(
            "SELECT member_id FROM members WHERE member_id = %s FOR UPDATE",
            (clean_id,),
        )
        if cursor.fetchone() is not None:
            raise ValueError(f"Member ID '{clean_id}' already exists.")

        cursor.execute(
            """
            INSERT INTO members (member_id, name, department)
            VALUES (%s, %s, %s)
            """,
            (clean_id, clean_name, clean_dept),
        )

    return {
        "member_id": clean_id,
        "name": clean_name,
        "department": clean_dept,
        "active_loans": 0,
    }


def update_member(member_id: str, name: str, department: str) -> Dict[str, Any]:
    """Update member name and department inside a transaction."""
    clean_id = member_id.strip()
    clean_name = name.strip()
    clean_dept = department.strip()

    if not clean_id:
        raise ValueError("Member ID is required.")
    if not clean_name or not clean_dept:
        raise ValueError("Name and Department cannot be empty.")
    if len(clean_name) > MAX_NAME_LEN:
        raise ValueError(f"Name must be at most {MAX_NAME_LEN} characters.")
    if len(clean_dept) > MAX_DEPARTMENT_LEN:
        raise ValueError(f"Department must be at most {MAX_DEPARTMENT_LEN} characters.")

    with transaction() as (_conn, cursor):
        cursor.execute(
            "SELECT * FROM members WHERE member_id = %s FOR UPDATE",
            (clean_id,),
        )
        if cursor.fetchone() is None:
            raise ValueError(f"Member '{clean_id}' not found.")

        cursor.execute(
            """
            UPDATE members
            SET name = %s, department = %s
            WHERE member_id = %s
            """,
            (clean_name, clean_dept, clean_id),
        )

    return {
        "member_id": clean_id,
        "name": clean_name,
        "department": clean_dept,
    }


def delete_member(member_id: str) -> Dict[str, Any]:
    """Delete a member only if no borrowing history exists in issues."""
    clean_id = member_id.strip()
    if not clean_id:
        raise ValueError("Member ID cannot be empty.")

    with transaction() as (_conn, cursor):
        cursor.execute(
            "SELECT * FROM members WHERE member_id = %s FOR UPDATE",
            (clean_id,),
        )
        member = cursor.fetchone()
        if member is None:
            raise ValueError(f"Member '{clean_id}' not found.")

        cursor.execute(
            "SELECT COUNT(*) AS total FROM issues WHERE member_id = %s",
            (clean_id,),
        )
        issue_count = int((cursor.fetchone() or {}).get("total", 0))
        if issue_count > 0:
            raise ValueError("Cannot delete member: this member has borrowing history.")

        cursor.execute("DELETE FROM members WHERE member_id = %s", (clean_id,))

    return member
