"""Dashboard analytics and reporting queries backed by live MySQL aggregations.

All metrics and chart datasets are computed directly in SQL against library_db.
"""

from datetime import date
from typing import Any, Dict, Optional

import pandas as pd

from database.queries import fetch_dataframe, fetch_one
from utils.fine_calculation import BORROW_LIMIT_DAYS


def get_dashboard_kpis(as_of_date: Optional[date] = None) -> Dict[str, int]:
    """Compute core dashboard KPI metrics using SQL aggregations."""
    ref_date = as_of_date or date.today()

    books_row = fetch_one(
        """
        SELECT
            COALESCE(SUM(total_copies), 0) AS total_books,
            COALESCE(SUM(available_copies), 0) AS available_copies
        FROM books
        """
    ) or {}

    members_row = fetch_one(
        """
        SELECT COUNT(*) AS total_members
        FROM members
        """
    ) or {}

    issues_row = fetch_one(
        """
        SELECT
            COUNT(*) AS total_issue_records,
            COALESCE(SUM(CASE WHEN return_date IS NULL THEN 1 ELSE 0 END), 0) AS currently_borrowed,
            COALESCE(
                SUM(
                    CASE
                        WHEN return_date IS NULL
                         AND DATEDIFF(%s, issue_date) > %s
                        THEN 1
                        ELSE 0
                    END
                ),
                0
            ) AS overdue_books
        FROM issues
        """,
        (ref_date, BORROW_LIMIT_DAYS),
    ) or {}

    return {
        "total_books": int(books_row.get("total_books", 0)),
        "available_copies": int(books_row.get("available_copies", 0)),
        "currently_borrowed": int(issues_row.get("currently_borrowed", 0)),
        "total_members": int(members_row.get("total_members", 0)),
        "total_issue_records": int(issues_row.get("total_issue_records", 0)),
        "overdue_books": int(issues_row.get("overdue_books", 0)),
    }


def get_book_availability_data() -> pd.DataFrame:
    """Return aggregated Available vs Borrowed copy counts."""
    row = fetch_one(
        """
        SELECT
            COALESCE(SUM(available_copies), 0) AS available,
            COALESCE(SUM(total_copies - available_copies), 0) AS borrowed
        FROM books
        """
    ) or {}

    available = int(row.get("available", 0))
    borrowed = int(row.get("borrowed", 0))
    if available == 0 and borrowed == 0:
        return pd.DataFrame(columns=["Status", "Copies"])

    return pd.DataFrame(
        [
            {"Status": "Available", "Copies": available},
            {"Status": "Borrowed", "Copies": borrowed},
        ]
    )


def get_circulation_overview() -> pd.DataFrame:
    """Return monthly issued and returned book counts."""
    return fetch_dataframe(
        """
        SELECT
            month_label AS Month,
            CAST(SUM(issued_count) AS UNSIGNED) AS Issued,
            CAST(SUM(returned_count) AS UNSIGNED) AS Returned
        FROM (
            SELECT
                DATE_FORMAT(issue_date, '%Y-%m') AS month_label,
                COUNT(*) AS issued_count,
                0 AS returned_count
            FROM issues
            GROUP BY DATE_FORMAT(issue_date, '%Y-%m')

            UNION ALL

            SELECT
                DATE_FORMAT(return_date, '%Y-%m') AS month_label,
                0 AS issued_count,
                COUNT(*) AS returned_count
            FROM issues
            WHERE return_date IS NOT NULL
            GROUP BY DATE_FORMAT(return_date, '%Y-%m')
        ) monthly
        GROUP BY month_label
        ORDER BY month_label ASC
        """
    )


def get_popular_books(limit: int = 5) -> pd.DataFrame:
    """Return the top most-issued books based on issue history."""
    return fetch_dataframe(
        """
        SELECT
            b.book_id AS BookID,
            b.title AS Title,
            COUNT(i.issue_id) AS Issues
        FROM issues i
        JOIN books b ON i.book_id = b.book_id
        GROUP BY b.book_id, b.title
        ORDER BY Issues DESC, b.title ASC
        LIMIT %s
        """,
        (limit,),
    )


def get_department_distribution() -> pd.DataFrame:
    """Return registered member counts grouped by department."""
    return fetch_dataframe(
        """
        SELECT
            department AS Department,
            COUNT(*) AS Members
        FROM members
        GROUP BY department
        ORDER BY Members DESC, department ASC
        """
    )


def get_recent_activity(limit: int = 10) -> pd.DataFrame:
    """Return the latest issue and return records."""
    return fetch_dataframe(
        """
        SELECT
            i.issue_id AS IssueID,
            i.book_id AS BookID,
            b.title AS Title,
            i.member_id AS MemberID,
            m.name AS Member,
            i.issue_date AS IssueDate,
            i.return_date AS ReturnDate,
            CASE
                WHEN i.return_date IS NULL THEN 'Currently Issued'
                ELSE 'Returned'
            END AS Status
        FROM issues i
        JOIN books b ON i.book_id = b.book_id
        JOIN members m ON i.member_id = m.member_id
        ORDER BY COALESCE(i.return_date, i.issue_date) DESC, i.issue_id DESC
        LIMIT %s
        """,
        (limit,),
    )


def get_table_counts() -> Dict[str, Any]:
    """Return lightweight row counts for sidebar/status diagnostics."""
    return {
        "books": int((fetch_one("SELECT COUNT(*) AS c FROM books") or {}).get("c", 0)),
        "members": int((fetch_one("SELECT COUNT(*) AS c FROM members") or {}).get("c", 0)),
        "issues": int((fetch_one("SELECT COUNT(*) AS c FROM issues") or {}).get("c", 0)),
    }


def _build_common_report_filters(
    book_search: str = "",
    member_search: str = "",
    department: str = "All",
    issue_date_from: Optional[date] = None,
    issue_date_to: Optional[date] = None,
):
    clauses = []
    params = []

    if book_search.strip():
        clauses.append("LOWER(b.title) LIKE LOWER(%s)")
        params.append(f"%{book_search.strip()}%")
    if member_search.strip():
        clauses.append("LOWER(m.name) LIKE LOWER(%s)")
        params.append(f"%{member_search.strip()}%")
    if department and department != "All":
        clauses.append("m.department = %s")
        params.append(department)
    if issue_date_from is not None:
        clauses.append("i.issue_date >= %s")
        params.append(issue_date_from)
    if issue_date_to is not None:
        clauses.append("i.issue_date <= %s")
        params.append(issue_date_to)

    return clauses, params


def get_borrowed_books_report(
    as_of_date: Optional[date] = None,
    book_search: str = "",
    member_search: str = "",
    department: str = "All",
    issue_date_from: Optional[date] = None,
    issue_date_to: Optional[date] = None,
    overdue_status: str = "All",
) -> pd.DataFrame:
    """Return currently borrowed (unreturned) books with live fine calculations."""
    ref_date = as_of_date or date.today()
    clauses = ["i.return_date IS NULL"]
    params: list = [
        ref_date,  # borrowed_days
        ref_date,  # overdue_days
        BORROW_LIMIT_DAYS,
        ref_date,  # current_fine
        BORROW_LIMIT_DAYS,
        2,
        ref_date,  # status CASE
        BORROW_LIMIT_DAYS,
    ]

    extra_clauses, extra_params = _build_common_report_filters(
        book_search=book_search,
        member_search=member_search,
        department=department,
        issue_date_from=issue_date_from,
        issue_date_to=issue_date_to,
    )
    clauses.extend(extra_clauses)
    params.extend(extra_params)

    if overdue_status == "Overdue Only":
        clauses.append("i.issue_date <= %s AND DATEDIFF(%s, i.issue_date) > %s")
        params.extend([ref_date, ref_date, BORROW_LIMIT_DAYS])
    elif overdue_status == "On Time":
        clauses.append("DATEDIFF(%s, i.issue_date) <= %s")
        params.extend([ref_date, BORROW_LIMIT_DAYS])

    where_sql = " AND ".join(clauses)
    query = f"""
        SELECT
            i.issue_id,
            i.book_id,
            b.title,
            i.member_id,
            m.name AS member_name,
            m.department,
            i.issue_date,
            GREATEST(DATEDIFF(%s, i.issue_date), 0) AS borrowed_days,
            GREATEST(DATEDIFF(%s, i.issue_date) - %s, 0) AS overdue_days,
            GREATEST(DATEDIFF(%s, i.issue_date) - %s, 0) * %s AS current_fine,
            CASE
                WHEN DATEDIFF(%s, i.issue_date) > %s THEN 'Overdue'
                ELSE 'Currently Borrowed'
            END AS status
        FROM issues i
        JOIN books b ON i.book_id = b.book_id
        JOIN members m ON i.member_id = m.member_id
        WHERE {where_sql}
        ORDER BY i.issue_date ASC, i.issue_id ASC
    """
    return fetch_dataframe(query, params)


def get_returned_books_report(
    book_search: str = "",
    member_search: str = "",
    department: str = "All",
    issue_date_from: Optional[date] = None,
    issue_date_to: Optional[date] = None,
    overdue_status: str = "All",
) -> pd.DataFrame:
    """Return completed (returned) book transactions with calculated return fine."""
    clauses = ["i.return_date IS NOT NULL"]
    params: list = [
        BORROW_LIMIT_DAYS,  # fine
        2,
    ]

    extra_clauses, extra_params = _build_common_report_filters(
        book_search=book_search,
        member_search=member_search,
        department=department,
        issue_date_from=issue_date_from,
        issue_date_to=issue_date_to,
    )
    clauses.extend(extra_clauses)
    params.extend(extra_params)

    if overdue_status == "Returned Late":
        clauses.append("DATEDIFF(i.return_date, i.issue_date) > %s")
        params.append(BORROW_LIMIT_DAYS)
    elif overdue_status == "Returned On Time":
        clauses.append("DATEDIFF(i.return_date, i.issue_date) <= %s")
        params.append(BORROW_LIMIT_DAYS)

    where_sql = " AND ".join(clauses)
    query = f"""
        SELECT
            i.issue_id,
            i.book_id,
            b.title,
            i.member_id,
            m.name AS member_name,
            m.department,
            i.issue_date,
            i.return_date,
            DATEDIFF(i.return_date, i.issue_date) AS borrowing_duration,
            GREATEST(DATEDIFF(i.return_date, i.issue_date) - %s, 0) * %s AS fine,
            'Returned' AS status
        FROM issues i
        JOIN books b ON i.book_id = b.book_id
        JOIN members m ON i.member_id = m.member_id
        WHERE {where_sql}
        ORDER BY i.return_date DESC, i.issue_id DESC
    """
    return fetch_dataframe(query, params)


def get_overdue_report(
    as_of_date: Optional[date] = None,
    book_search: str = "",
    member_search: str = "",
    department: str = "All",
    issue_date_from: Optional[date] = None,
    issue_date_to: Optional[date] = None,
) -> pd.DataFrame:
    """Return overdue active issues strictly excluding returned and future-dated records."""
    ref_date = as_of_date or date.today()
    clauses = [
        "i.return_date IS NULL",
        "i.issue_date <= %s",
        "DATEDIFF(%s, i.issue_date) > %s",
    ]
    params: list = [
        ref_date,  # borrowed_days
        ref_date,  # overdue_days
        BORROW_LIMIT_DAYS,
        ref_date,  # current_fine
        BORROW_LIMIT_DAYS,
        2,
        ref_date,  # issue_date <= ref_date
        ref_date,  # DATEDIFF > limit
        BORROW_LIMIT_DAYS,
    ]

    extra_clauses, extra_params = _build_common_report_filters(
        book_search=book_search,
        member_search=member_search,
        department=department,
        issue_date_from=issue_date_from,
        issue_date_to=issue_date_to,
    )
    clauses.extend(extra_clauses)
    params.extend(extra_params)

    where_sql = " AND ".join(clauses)
    query = f"""
        SELECT
            i.issue_id,
            i.book_id,
            b.title,
            i.member_id,
            m.name AS member_name,
            m.department,
            i.issue_date,
            DATEDIFF(%s, i.issue_date) AS borrowed_days,
            DATEDIFF(%s, i.issue_date) - %s AS overdue_days,
            (DATEDIFF(%s, i.issue_date) - %s) * %s AS current_fine,
            'Overdue' AS status
        FROM issues i
        JOIN books b ON i.book_id = b.book_id
        JOIN members m ON i.member_id = m.member_id
        WHERE {where_sql}
        ORDER BY overdue_days DESC, i.issue_date ASC
    """
    return fetch_dataframe(query, params)
