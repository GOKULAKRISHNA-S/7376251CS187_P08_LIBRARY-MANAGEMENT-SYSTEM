"""Pure date validation and late-fine calculation utilities.

Preserves existing library rules:
- Borrowing period: 14 days
- Fine rate: Rs. 2 per overdue day
"""

from datetime import date
from typing import Union

BORROW_LIMIT_DAYS = 14
FINE_PER_OVERDUE_DAY = 2


def is_leap_year(year: int) -> bool:
    """Return True if year is a Gregorian leap year."""
    if year % 400 == 0:
        return True
    if year % 100 == 0:
        return False
    return year % 4 == 0


def days_in_month(month: int, year: int) -> int:
    """Return the number of days in the given month and year."""
    if month == 2:
        return 29 if is_leap_year(year) else 28
    if month in (4, 6, 9, 11):
        return 30
    return 31


def validate_date(date_string: str) -> bool:
    """Validate a date string in DD-MM-YYYY format."""
    if len(date_string) != 10:
        return False
    if date_string[2] != "-" or date_string[5] != "-":
        return False
    if not (
        date_string[0:2].isdigit()
        and date_string[3:5].isdigit()
        and date_string[6:10].isdigit()
    ):
        return False
    day = int(date_string[0:2])
    month = int(date_string[3:5])
    year = int(date_string[6:10])
    if year < 1000 or month < 1 or month > 12:
        return False
    return 1 <= day <= days_in_month(month, year)


def date_to_days(date_value: Union[date, str]) -> int:
    """Convert a date object or DD-MM-YYYY string to an ordinal day count."""
    if isinstance(date_value, date):
        date_value = date_value.strftime("%d-%m-%Y")
    day_str, month_str, year_str = date_value.split("-")
    day, month, year = int(day_str), int(month_str), int(year_str)

    total = 0
    for y in range(1, year):
        total += 366 if is_leap_year(y) else 365
    for m in range(1, month):
        total += days_in_month(m, year)
    return total + day


def days_between(start: Union[date, str], end: Union[date, str]) -> int:
    """Return number of days from start to end; raise ValueError if invalid."""
    start_str = start.strftime("%d-%m-%Y") if isinstance(start, date) else start
    end_str = end.strftime("%d-%m-%Y") if isinstance(end, date) else end

    if not validate_date(start_str) or not validate_date(end_str):
        raise ValueError("Invalid date format. Expected DD-MM-YYYY.")

    start_days = date_to_days(start_str)
    end_days = date_to_days(end_str)
    if end_days < start_days:
        raise ValueError("End date cannot be before start date.")
    return end_days - start_days


def calculate_fine(issue_date: Union[date, str], return_date: Union[date, str]) -> int:
    """Calculate overdue fine (Rs. 2/day after 14 days)."""
    borrowed_days = days_between(issue_date, return_date)
    if borrowed_days <= BORROW_LIMIT_DAYS:
        return 0
    return (borrowed_days - BORROW_LIMIT_DAYS) * FINE_PER_OVERDUE_DAY
