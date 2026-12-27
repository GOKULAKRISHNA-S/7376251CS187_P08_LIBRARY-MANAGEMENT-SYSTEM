"""Book management business logic backed by MySQL library_db."""

from typing import Any, Dict, List, Optional

import pandas as pd

from database.queries import fetch_all, fetch_dataframe, fetch_one, transaction

MAX_BOOK_ID_LEN = 10
MAX_TITLE_LEN = 150
MAX_AUTHOR_LEN = 100

SORT_COLUMNS = {
    "Book ID": "book_id",
    "Title": "title",
    "Author": "author",
    "Total Copies": "total_copies",
    "Available Copies": "available_copies",
    "Borrowed Copies": "borrowed_copies",
}


def get_book_summary() -> Dict[str, int]:
    """Return aggregated inventory metrics computed in SQL."""
    row = fetch_one(
        """
        SELECT
            COUNT(*) AS total_titles,
            COALESCE(SUM(total_copies), 0) AS total_copies,
            COALESCE(SUM(available_copies), 0) AS available_copies,
            COALESCE(SUM(total_copies - available_copies), 0) AS borrowed_copies,
            COALESCE(SUM(CASE WHEN available_copies = 0 THEN 1 ELSE 0 END), 0) AS out_of_stock
        FROM books
        """
    ) or {}
    return {
        "total_titles": int(row.get("total_titles", 0)),
        "total_copies": int(row.get("total_copies", 0)),
        "available_copies": int(row.get("available_copies", 0)),
        "borrowed_copies": int(row.get("borrowed_copies", 0)),
        "out_of_stock": int(row.get("out_of_stock", 0)),
    }


def get_books(
    search: str = "",
    availability_filter: str = "All",
    sort_by: str = "Book ID",
    ascending: bool = True,
) -> pd.DataFrame:
    """Fetch books with optional case-insensitive search, filter, and sorting."""
    clauses: List[str] = []
    params: List[Any] = []

    term = search.strip()
    if term:
        pattern = f"%{term}%"
        clauses.append("(LOWER(title) LIKE LOWER(%s) OR LOWER(author) LIKE LOWER(%s))")
        params.extend([pattern, pattern])

    if availability_filter == "Available":
        clauses.append("available_copies > 0")
    elif availability_filter == "Out of Stock":
        clauses.append("available_copies = 0")
    elif availability_filter == "Has Borrowed":
        clauses.append("(total_copies - available_copies) > 0")

    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    order_col = SORT_COLUMNS.get(sort_by, "book_id")
    direction = "ASC" if ascending else "DESC"

    query = f"""
        SELECT
            book_id,
            title,
            author,
            total_copies,
            available_copies,
            (total_copies - available_copies) AS borrowed_copies
        FROM books
        {where_sql}
        ORDER BY {order_col} {direction}, book_id ASC
    """
    return fetch_dataframe(query, params)


def list_books_basic() -> List[Dict[str, Any]]:
    """Return all books ordered by book_id for selection widgets."""
    return fetch_all(
        """
        SELECT
            book_id,
            title,
            author,
            total_copies,
            available_copies,
            (total_copies - available_copies) AS borrowed_copies
        FROM books
        ORDER BY book_id ASC
        """
    )


def get_book_by_id(book_id: str) -> Optional[Dict[str, Any]]:
    """Return a single book record by ID, or None if not found."""
    clean_id = book_id.strip()
    if not clean_id:
        return None
    return fetch_one(
        """
        SELECT
            book_id,
            title,
            author,
            total_copies,
            available_copies,
            (total_copies - available_copies) AS borrowed_copies
        FROM books
        WHERE book_id = %s
        """,
        (clean_id,),
    )


def get_book_issue_count(book_id: str) -> int:
    """Return total historical issue records referencing this book."""
    row = fetch_one(
        "SELECT COUNT(*) AS total FROM issues WHERE book_id = %s",
        (book_id.strip(),),
    ) or {}
    return int(row.get("total", 0))


def add_book(book_id: str, title: str, author: str, total_copies: int) -> Dict[str, Any]:
    """Insert a new book with available_copies initialized equal to total_copies."""
    clean_id = book_id.strip()
    clean_title = title.strip()
    clean_author = author.strip()

    if not clean_id or not clean_title or not clean_author:
        raise ValueError("Book ID, Title, and Author are required.")
    if len(clean_id) > MAX_BOOK_ID_LEN:
        raise ValueError(f"Book ID must be at most {MAX_BOOK_ID_LEN} characters.")
    if len(clean_title) > MAX_TITLE_LEN:
        raise ValueError(f"Title must be at most {MAX_TITLE_LEN} characters.")
    if len(clean_author) > MAX_AUTHOR_LEN:
        raise ValueError(f"Author must be at most {MAX_AUTHOR_LEN} characters.")
    if not isinstance(total_copies, int) or total_copies <= 0:
        raise ValueError("Total copies must be a positive whole number.")

    with transaction() as (_conn, cursor):
        cursor.execute(
            "SELECT book_id FROM books WHERE book_id = %s FOR UPDATE",
            (clean_id,),
        )
        if cursor.fetchone() is not None:
            raise ValueError(f"Book ID '{clean_id}' already exists.")

        cursor.execute(
            """
            INSERT INTO books
            (book_id, title, author, total_copies, available_copies)
            VALUES (%s, %s, %s, %s, %s)
            """,
            (clean_id, clean_title, clean_author, total_copies, total_copies),
        )

    return {
        "book_id": clean_id,
        "title": clean_title,
        "author": clean_author,
        "total_copies": total_copies,
        "available_copies": total_copies,
        "borrowed_copies": 0,
    }


def update_book(
    book_id: str,
    title: str,
    author: str,
    new_available_copies: Optional[int] = None,
) -> Dict[str, Any]:
    """Update book details while preserving existing availability restrictions."""
    clean_id = book_id.strip()
    clean_title = title.strip()
    clean_author = author.strip()

    if not clean_id:
        raise ValueError("Book ID is required.")
    if not clean_title or not clean_author:
        raise ValueError("Title and Author cannot be empty.")
    if len(clean_title) > MAX_TITLE_LEN:
        raise ValueError(f"Title must be at most {MAX_TITLE_LEN} characters.")
    if len(clean_author) > MAX_AUTHOR_LEN:
        raise ValueError(f"Author must be at most {MAX_AUTHOR_LEN} characters.")

    with transaction() as (_conn, cursor):
        cursor.execute(
            "SELECT * FROM books WHERE book_id = %s FOR UPDATE",
            (clean_id,),
        )
        book = cursor.fetchone()
        if book is None:
            raise ValueError(f"Book '{clean_id}' not found.")

        total_copies = int(book["total_copies"])
        current_available = int(book["available_copies"])
        borrowed = total_copies - current_available

        target_available = current_available
        if new_available_copies is not None and int(new_available_copies) != current_available:
            if borrowed > 0:
                raise ValueError(
                    "Cannot manually update availability while copies are currently borrowed."
                )
            if not (0 <= int(new_available_copies) <= total_copies):
                raise ValueError(
                    f"Available copies must be between 0 and {total_copies}."
                )
            target_available = int(new_available_copies)

        cursor.execute(
            """
            UPDATE books
            SET title = %s,
                author = %s,
                available_copies = %s
            WHERE book_id = %s
            """,
            (clean_title, clean_author, target_available, clean_id),
        )

    return {
        "book_id": clean_id,
        "title": clean_title,
        "author": clean_author,
        "total_copies": total_copies,
        "available_copies": target_available,
        "borrowed_copies": total_copies - target_available,
    }


def increase_copies(book_id: str, additional_copies: int) -> Dict[str, Any]:
    """Increase both total_copies and available_copies for an existing book."""
    clean_id = book_id.strip()
    if not clean_id:
        raise ValueError("Book ID is required.")
    if not isinstance(additional_copies, int) or additional_copies <= 0:
        raise ValueError("Additional copies must be a positive whole number.")

    with transaction() as (_conn, cursor):
        cursor.execute(
            "SELECT * FROM books WHERE book_id = %s FOR UPDATE",
            (clean_id,),
        )
        book = cursor.fetchone()
        if book is None:
            raise ValueError(f"Book '{clean_id}' not found.")

        cursor.execute(
            """
            UPDATE books
            SET total_copies = total_copies + %s,
                available_copies = available_copies + %s
            WHERE book_id = %s
            """,
            (additional_copies, additional_copies, clean_id),
        )

        new_total = int(book["total_copies"]) + additional_copies
        new_available = int(book["available_copies"]) + additional_copies

    return {
        "book_id": clean_id,
        "title": book["title"],
        "author": book["author"],
        "total_copies": new_total,
        "available_copies": new_available,
        "borrowed_copies": new_total - new_available,
    }


def delete_book(book_id: str) -> Dict[str, Any]:
    """Delete a book only if it has no borrowing history and no active loans."""
    clean_id = book_id.strip()
    if not clean_id:
        raise ValueError("Book ID cannot be empty.")

    with transaction() as (_conn, cursor):
        cursor.execute(
            "SELECT * FROM books WHERE book_id = %s FOR UPDATE",
            (clean_id,),
        )
        book = cursor.fetchone()
        if book is None:
            raise ValueError(f"Book '{clean_id}' not found.")

        cursor.execute(
            "SELECT COUNT(*) AS total FROM issues WHERE book_id = %s",
            (clean_id,),
        )
        issue_count = int((cursor.fetchone() or {}).get("total", 0))
        if issue_count > 0:
            raise ValueError("Cannot delete book: this book has borrowing history.")

        borrowed = int(book["total_copies"]) - int(book["available_copies"])
        if borrowed > 0:
            raise ValueError("Cannot delete book: some copies are currently borrowed.")

        cursor.execute("DELETE FROM books WHERE book_id = %s", (clean_id,))

    return book
