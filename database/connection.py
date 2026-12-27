"""MySQL connection management using environment variables."""

from contextlib import contextmanager
import os
from pathlib import Path
from typing import Any, Dict, Iterator, Optional

from dotenv import load_dotenv
import mysql.connector
from mysql.connector import Error as MySQLError
from mysql.connector.connection import MySQLConnection

# Load .env from project root without overriding explicit environment variables.
_PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(_PROJECT_ROOT / ".env")


class DatabaseError(Exception):
    """Raised when a database connection or configuration error occurs."""


def get_db_config() -> Dict[str, Any]:
    """Build MySQL connection configuration from environment variables."""
    host = os.getenv("DB_HOST", "localhost")
    port_raw = os.getenv("DB_PORT", "3306")
    user = os.getenv("DB_USER")
    password = os.getenv("DB_PASSWORD")
    database = os.getenv("DB_NAME", "library_db")

    missing = [
        name
        for name, value in (("DB_USER", user), ("DB_PASSWORD", password))
        if value is None or value == ""
    ]
    if missing:
        raise DatabaseError(
            "Database configuration is incomplete. Please verify your .env settings."
        )

    try:
        port = int(port_raw)
    except ValueError as exc:
        raise DatabaseError("Database port configuration is invalid.") from exc

    return {
        "host": host,
        "port": port,
        "user": user,
        "password": password,
        "database": database,
        "autocommit": False,
        "connection_timeout": 10,
    }


def get_connection() -> MySQLConnection:
    """Create and return a new MySQL connection using mysql.connector."""
    config = get_db_config()
    try:
        conn = mysql.connector.connect(**config)
        if not conn.is_connected():
            raise DatabaseError("Unable to establish a MySQL connection.")
        return conn
    except MySQLError as exc:
        raise DatabaseError(
            "Unable to connect to the database. Please ensure MySQL is running and try again."
        ) from exc


@contextmanager
def managed_connection(transactional: bool = False) -> Iterator[MySQLConnection]:
    """Yield a MySQL connection and always close it on exit.

    When transactional=True, starts a transaction, commits on clean exit,
    and rolls back on any exception.
    """
    conn: Optional[MySQLConnection] = None
    try:
        conn = get_connection()
        if transactional:
            conn.start_transaction()
        yield conn
        if transactional and conn.is_connected():
            conn.commit()
    except Exception:
        if transactional and conn is not None and conn.is_connected():
            conn.rollback()
        raise
    finally:
        if conn is not None and conn.is_connected():
            conn.close()


@contextmanager
def managed_cursor(
    conn: MySQLConnection,
    dictionary: bool = True,
) -> Iterator[Any]:
    """Yield a cursor for an existing connection and always close it on exit."""
    cursor = conn.cursor(dictionary=dictionary)
    try:
        yield cursor
    finally:
        cursor.close()


def test_connection() -> Dict[str, Any]:
    """Verify live MySQL connectivity without modifying any data."""
    try:
        with managed_connection() as conn:
            with managed_cursor(conn, dictionary=True) as cursor:
                cursor.execute(
                    "SELECT DATABASE() AS db_name, VERSION() AS server_version"
                )
                row = cursor.fetchone() or {}
        return {
            "connected": True,
            "database": row.get("db_name"),
            "version": row.get("server_version"),
            "error": None,
        }
    except DatabaseError as exc:
        return {
            "connected": False,
            "database": None,
            "version": None,
            "error": str(exc),
        }
