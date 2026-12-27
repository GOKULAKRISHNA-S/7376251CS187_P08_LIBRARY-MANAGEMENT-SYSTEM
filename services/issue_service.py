"""Issue and return transaction business logic backed by MySQL library_db.

Preserves all existing business rules and InnoDB concurrency safety:
- Explicit transaction with SELECT ... FOR UPDATE row locks.
- Maximum 3 active loans per member.
- Borrowing period: 14 days; fine rate: Rs. 2 per overdue day.
- No schema changes and no separate fine table.
"""

from datetime import date
from typing import Any, Dict, List, Optional

import pandas as pd

from database.queries import fetch_all, fetch_dataframe, fetch_one, transaction
from utils.fine_calculation import (
    BORROW_LIMIT_DAYS,
    FINE_PER_OVERDUE_DAY,
    calculate_fine,
    days_between,
)

MAX_ACTIVE_LOANS = 3


def get_circulation_summary(as_of_date: Optional[date] = None) -> Dict[str, int]:
    """Return SQL-aggregated circulation KPIs."""
    ref_date = as_of_date or date.today()
    row = fetch_one(
        """
        SELECT
            COUNT(*) AS total_issues,
            COALESCE(SUM(CASE WHEN return_date IS NULL THEN 1 ELSE 0 END), 0) AS active_issues,
            COALESCE(SUM(CASE WHEN return_date IS NOT NULL THEN 1 ELSE 0 END), 0) AS returned_issues,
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
            ) AS overdue_issues
        FROM issues
        """,
        (ref_date, BORROW_LIMIT_DAYS),
    ) or {}
    return {
        "total_issues": int(row.get("total_issues", 0)),
        "active_issues": int(row.get("active_issues", 0)),
        "returned_issues": int(row.get("returned_issues", 0)),
        "overdue_issues": int(row.get("overdue_issues", 0)),
    }


def preview_fine(issue_date: date, return_date: date) -> Dict[str, int]:
    """Calculate borrowed days, overdue days, and fine without modifying DB."""
    borrowed_days = days_between(issue_date, return_date)
    overdue_days = max(0, borrowed_days - BORROW_LIMIT_DAYS)
    fine = calculate_fine(issue_date, return_date)
    return {
        "borrowed_days": borrowed_days,
        "overdue_days": overdue_days,
        "fine": fine,
    }


def get_active_issues_list() -> List[Dict[str, Any]]:
    """Return all currently active (unreturned) issues joined with book & member details."""
    return fetch_all(
        """
        SELECT
            i.issue_id,
            i.book_id,
            b.title,
            i.member_id,
            m.name AS member_name,
            m.department,
            i.issue_date
        FROM issues i
        JOIN books b ON i.book_id = b.book_id
        JOIN members m ON i.member_id = m.member_id
        WHERE i.return_date IS NULL
        ORDER BY i.issue_date ASC, i.issue_id ASC
        """
    )


def get_active_issues_df(as_of_date: Optional[date] = None) -> pd.DataFrame:
    """Return currently active issues with calculated borrowed/overdue days and accrued fine."""
    ref_date = as_of_date or date.today()
    df = fetch_dataframe(
        """
        SELECT
            i.issue_id,
            i.book_id,
            b.title,
            i.member_id,
            m.name AS member_name,
            i.issue_date,
            GREATEST(DATEDIFF(%s, i.issue_date), 0) AS borrowed_days,
            GREATEST(DATEDIFF(%s, i.issue_date) - %s, 0) AS overdue_days,
            GREATEST(DATEDIFF(%s, i.issue_date) - %s, 0) * %s AS estimated_fine
        FROM issues i
        JOIN books b ON i.book_id = b.book_id
        JOIN members m ON i.member_id = m.member_id
        WHERE i.return_date IS NULL
        ORDER BY i.issue_date ASC, i.issue_id ASC
        """,
        (
            ref_date,
            ref_date,
            BORROW_LIMIT_DAYS,
            ref_date,
            BORROW_LIMIT_DAYS,
            FINE_PER_OVERDUE_DAY,
        ),
    )
    return df


def get_issue_history_df(status_filter: str = "All") -> pd.DataFrame:
    """Return issue history filtered by All, Active, or Returned."""
    where_sql = ""
    if status_filter == "Active":
        where_sql = "WHERE i.return_date IS NULL"
    elif status_filter == "Returned":
        where_sql = "WHERE i.return_date IS NOT NULL"

    return fetch_dataframe(
        f"""
        SELECT
            i.issue_id,
            i.book_id,
            b.title,
            i.member_id,
            m.name AS member_name,
            i.issue_date,
            i.return_date,
            CASE
                WHEN i.return_date IS NULL THEN 'Currently Issued'
                ELSE 'Returned'
            END AS status
        FROM issues i
        JOIN books b ON i.book_id = b.book_id
        JOIN members m ON i.member_id = m.member_id
        {where_sql}
        ORDER BY i.issue_id DESC
        """
    )


def get_returned_issues_df() -> pd.DataFrame:
    """Return returned issue records with borrowed days and calculated fine."""
    return fetch_dataframe(
        """
        SELECT
            i.issue_id,
            i.book_id,
            b.title,
            i.member_id,
            m.name AS member_name,
            i.issue_date,
            i.return_date,
            DATEDIFF(i.return_date, i.issue_date) AS borrowed_days,
            GREATEST(DATEDIFF(i.return_date, i.issue_date) - %s, 0) AS overdue_days,
            GREATEST(DATEDIFF(i.return_date, i.issue_date) - %s, 0) * %s AS fine
        FROM issues i
        JOIN books b ON i.book_id = b.book_id
        JOIN members m ON i.member_id = m.member_id
        WHERE i.return_date IS NOT NULL
        ORDER BY i.return_date DESC, i.issue_id DESC
        """,
        (BORROW_LIMIT_DAYS, BORROW_LIMIT_DAYS, FINE_PER_OVERDUE_DAY),
    )


def issue_book(
    book_id: str,
    member_id: str,
    issue_date: Optional[date] = None,
) -> Dict[str, Any]:
    """Issue a book to a member atomically using SELECT ... FOR UPDATE."""
    clean_book_id = book_id.strip()
    clean_member_id = member_id.strip()
    effective_date = issue_date or date.today()

    if not clean_book_id or not clean_member_id:
        raise ValueError("Book ID and Member ID are required.")

    with transaction() as (_conn, cursor):
        # Lock book row
        cursor.execute(
            "SELECT * FROM books WHERE book_id = %s FOR UPDATE",
            (clean_book_id,),
        )
        book = cursor.fetchone()
        if book is None:
            raise ValueError(f"Book '{clean_book_id}' not found.")
        if int(book["available_copies"]) <= 0:
            raise ValueError(f"No copies available for '{book['title']}'.")

        # Lock member row
        cursor.execute(
            "SELECT * FROM members WHERE member_id = %s FOR UPDATE",
            (clean_member_id,),
        )
        member = cursor.fetchone()
        if member is None:
            raise ValueError(f"Member '{clean_member_id}' not found.")

        # Enforce max 3 active loans per member
        cursor.execute(
            """
            SELECT COUNT(*) AS total
            FROM issues
            WHERE member_id = %s
              AND return_date IS NULL
            """,
            (clean_member_id,),
        )
        active_loans = int((cursor.fetchone() or {}).get("total", 0))
        if active_loans >= MAX_ACTIVE_LOANS:
            raise ValueError(
                f"Member '{member['name']}' already has {MAX_ACTIVE_LOANS} active loans."
            )

        # Insert issue record and decrement available_copies atomically
        cursor.execute(
            """
            INSERT INTO issues (book_id, member_id, issue_date, return_date)
            VALUES (%s, %s, %s, NULL)
            """,
            (clean_book_id, clean_member_id, effective_date),
        )
        issue_id = int(cursor.lastrowid)

        cursor.execute(
            """
            UPDATE books
            SET available_copies = available_copies - 1
            WHERE book_id = %s
            """,
            (clean_book_id,),
        )

    return {
        "issue_id": issue_id,
        "book_id": clean_book_id,
        "book_title": book["title"],
        "member_id": clean_member_id,
        "member_name": member["name"],
        "issue_date": effective_date,
        "available_copies_after": int(book["available_copies"]) - 1,
    }


def return_book(
    issue_id: int,
    return_date: Optional[date] = None,
) -> Dict[str, Any]:
    """Return an active issue record atomically using SELECT ... FOR UPDATE."""
    effective_return = return_date or date.today()
    if not isinstance(issue_id, int) or issue_id <= 0:
        raise ValueError("A valid Issue ID is required.")

    with transaction() as (_conn, cursor):
        # Lock issue row
        cursor.execute(
            "SELECT * FROM issues WHERE issue_id = %s FOR UPDATE",
            (issue_id,),
        )
        issue = cursor.fetchone()
        if issue is None:
            raise ValueError(f"Issue record #{issue_id} not found.")
        if issue["return_date"] is not None:
            raise ValueError(
                f"Issue record #{issue_id} has already been returned on {issue['return_date']}."
            )

        issue_date: date = issue["issue_date"]
        if effective_return < issue_date:
            raise ValueError("Return date cannot be before issue date.")

        # Validate & calculate fine using existing pure logic
        borrowed_days = days_between(issue_date, effective_return)
        fine = calculate_fine(issue_date, effective_return)

        # Lock corresponding book row
        cursor.execute(
            "SELECT * FROM books WHERE book_id = %s FOR UPDATE",
            (issue["book_id"],),
        )
        book = cursor.fetchone()
        if book is None:
            raise ValueError(f"Associated book '{issue['book_id']}' not found.")

        # Update issue record and increment available_copies atomically
        cursor.execute(
            """
            UPDATE issues
            SET return_date = %s
            WHERE issue_id = %s
            """,
            (effective_return, issue_id),
        )
        cursor.execute(
            """
            UPDATE books
            SET available_copies = available_copies + 1
            WHERE book_id = %s
            """,
            (issue["book_id"],),
        )

    return {
        "issue_id": issue_id,
        "book_id": issue["book_id"],
        "book_title": book["title"],
        "member_id": issue["member_id"],
        "issue_date": issue_date,
        "return_date": effective_return,
        "borrowed_days": borrowed_days,
        "overdue_days": max(0, borrowed_days - BORROW_LIMIT_DAYS),
        "fine": fine,
        "available_copies_after": int(book["available_copies"]) + 1,
    }
