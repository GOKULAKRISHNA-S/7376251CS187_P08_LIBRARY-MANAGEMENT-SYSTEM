"""Reusable parameterized query helpers for MySQL."""

from contextlib import contextmanager
from typing import Any, Dict, Iterator, List, Optional, Sequence, Tuple, Union

import pandas as pd
from mysql.connector import Error as MySQLError
from mysql.connector.connection import MySQLConnection

from database.connection import DatabaseError, managed_connection, managed_cursor

Params = Optional[Union[Sequence[Any], Dict[str, Any]]]


def fetch_all(
    query: str,
    params: Params = None,
    conn: Optional[MySQLConnection] = None,
) -> List[Dict[str, Any]]:
    """Execute a parameterized SELECT query and return rows as dictionaries."""
    try:
        if conn is not None:
            with managed_cursor(conn, dictionary=True) as cursor:
                cursor.execute(query, params or ())
                return cursor.fetchall()

        with managed_connection() as managed_conn:
            with managed_cursor(managed_conn, dictionary=True) as cursor:
                cursor.execute(query, params or ())
                return cursor.fetchall()
    except MySQLError as exc:
        raise DatabaseError("Unable to retrieve data from the database right now.") from exc


def fetch_one(
    query: str,
    params: Params = None,
    conn: Optional[MySQLConnection] = None,
) -> Optional[Dict[str, Any]]:
    """Execute a parameterized SELECT query and return a single row or None."""
    try:
        if conn is not None:
            with managed_cursor(conn, dictionary=True) as cursor:
                cursor.execute(query, params or ())
                return cursor.fetchone()

        with managed_connection() as managed_conn:
            with managed_cursor(managed_conn, dictionary=True) as cursor:
                cursor.execute(query, params or ())
                return cursor.fetchone()
    except MySQLError as exc:
        raise DatabaseError("Unable to retrieve data from the database right now.") from exc


def fetch_dataframe(
    query: str,
    params: Params = None,
    conn: Optional[MySQLConnection] = None,
) -> pd.DataFrame:
    """Execute a parameterized SELECT query and return results as a DataFrame."""
    try:
        if conn is not None:
            with managed_cursor(conn, dictionary=True) as cursor:
                cursor.execute(query, params or ())
                rows = cursor.fetchall()
                columns = list(cursor.column_names) if cursor.column_names else []
        else:
            with managed_connection() as managed_conn:
                with managed_cursor(managed_conn, dictionary=True) as cursor:
                    cursor.execute(query, params or ())
                    rows = cursor.fetchall()
                    columns = list(cursor.column_names) if cursor.column_names else []
        return pd.DataFrame(rows, columns=columns)
    except MySQLError as exc:
        raise DatabaseError("Unable to retrieve data from the database right now.") from exc


def execute_write(
    query: str,
    params: Params = None,
) -> int:
    """Execute a single parameterized INSERT/UPDATE/DELETE in a transaction.

    Commits on success, rolls back on error, and returns affected row count.
    """
    try:
        with managed_connection(transactional=True) as conn:
            with managed_cursor(conn, dictionary=False) as cursor:
                cursor.execute(query, params or ())
                return cursor.rowcount
    except MySQLError as exc:
        raise DatabaseError("Unable to save changes to the database. Please verify your input and try again.") from exc


@contextmanager
def transaction() -> Iterator[Tuple[MySQLConnection, Any]]:
    """Provide a transactional (connection, cursor) pair with auto rollback."""
    with managed_connection(transactional=True) as conn:
        with managed_cursor(conn, dictionary=True) as cursor:
            try:
                yield conn, cursor
            except MySQLError as exc:
                raise DatabaseError("Transaction could not be completed and was rolled back.") from exc
