"""Compatibility wrapper for existing CLI module (main.py).

Credentials are loaded from environment variables via database.connection.
"""

from database.connection import DatabaseError, get_connection as _get_connection


def get_connection():
    """Return a live MySQL connection, or None if connection fails."""
    try:
        return _get_connection()
    except DatabaseError:
        return None
