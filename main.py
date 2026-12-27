from db import get_connection
from datetime import date , datetime 

def view_books():
    conn = get_connection()
    if conn is None:
        return
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute("SELECT * FROM books")
        books = cursor.fetchall()
        if not books:
            print("No Books Available")
            return
        for book in books:
            print("\nBook ID:", book["book_id"])
            print("Title:", book["title"])
            print("Author:", book["author"])
            print("Total Copies:", book["total_copies"])
            print("Available:", book["available_copies"])
            borrowed = book["total_copies"] - book["available_copies"]
            print("Borrowed:", borrowed)
            print("-----------------------")
    except Exception as error:
        print("Database Error:", error)
    finally:
        cursor.close()
        conn.close()

def add_book():
    book_id = input("Enter Book ID: ").strip()
    title = input("Enter Title: ").strip()
    author = input("Enter Author: ").strip()
    if not book_id or not title or not author:
        print("Fields cannot be empty!")
        return
    try:
        total = int(input("Enter Total Number of Copies: "))
        if total <= 0:
            print("Copies must be positive!")
            return
    except ValueError:
        print("Enter a valid number!")
        return
    conn = get_connection()
    if conn is None:
        return
    cursor = conn.cursor()
    try:
        query = """
        INSERT INTO books
        (book_id, title, author, total_copies, available_copies)
        VALUES (%s, %s, %s, %s, %s)
        """
        values = (book_id, title, author, total, total)
        cursor.execute(query, values)
        conn.commit()
        print("Book added successfully!")
    except Exception as error:
        conn.rollback()
        print("Error:", error)
    finally:
        cursor.close()
        conn.close()


def search_book():
    search = input("Enter title or author: ").strip()
    if search == "":
        print("Search cannot be empty!")
        return
    conn = get_connection()
    if conn is None:
        return
    cursor = conn.cursor(dictionary=True)
    try:
        query = """
        SELECT * FROM books
        WHERE LOWER(title) LIKE LOWER(%s)
        OR LOWER(author) LIKE LOWER(%s)
        """
        value = "%" + search + "%"
        cursor.execute(query, (value, value))
        books = cursor.fetchall()
        if not books:
            print("Book not found!")
            return
        for book in books :
            print("\nBook Found!")
            print("Book ID:", book["book_id"])
            print("Title:", book["title"])
            print("Author:", book["author"])
            print("Total Copies:", book["total_copies"])
            print("Available:", book["available_copies"])
            print("Borrowed:", book["total_copies"] - book["available_copies"])
            print("-----------------------")
    except Exception as error:
        print("Database Error:", error)
    finally:
        cursor.close()
        conn.close()


def update_book():
    book_id = input("Enter Book ID: ").strip()
    conn = get_connection()
    if conn is None:
        return
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute(
            "SELECT * FROM books WHERE book_id = %s",
            (book_id,)
        )
        book = cursor.fetchone()
        if book is None:
            print("Book not found!")
            return
        borrowed = book["total_copies"] - book["available_copies"]
        try:
            new_available = int(
                input("Enter available copies: ")
            )
        except ValueError:
            print("Enter a valid number!")
            return
        if borrowed > 0:
            print("Cannot manually update availability while books are issued!")
            return
        if not (0 <= new_available <= book["total_copies"]):
            print("Invalid number of copies!")
            return
        cursor.execute(
            """
            UPDATE books
            SET available_copies = %s
            WHERE book_id = %s
            """,
            (new_available, book_id)
        )
        conn.commit()
        print("Book updated successfully!")
    except Exception as error:
        conn.rollback()
        print("Database Error:", error)
    finally:
        cursor.close()
        conn.close()


def increase_copies():
    book_id = input("Enter Book ID: ").strip()
    try:
        additional = int(input("Enter additional copies: "))
        if additional <= 0:
            print("Copies must be positive!")
            return
    except ValueError:
        print("Enter a valid number!")
        return
    conn = get_connection()
    if conn is None:
        return
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute(
            "SELECT * FROM books WHERE book_id = %s",
            (book_id,)
        )
        book = cursor.fetchone()
        if book is None:
            print("Book not found!")
            return
        cursor.execute(
            """
            UPDATE books
            SET total_copies = total_copies + %s,
                available_copies = available_copies + %s
            WHERE book_id = %s
            """,
            (additional, additional, book_id)
        )
        conn.commit()
        print("Copies increased successfully!")
        print("New Total:", book["total_copies"] + additional)
        print("New Available:", book["available_copies"] + additional)
    except Exception as error:
        conn.rollback()
        print("Database Error:", error)
    finally:
        cursor.close()
        conn.close()

def delete_book():
    book_id = input("Enter Book ID to delete: ").strip()
    if not book_id:
        print("Book ID cannot be empty!")
        return
    conn = get_connection()
    if conn is None:
        return
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute(
            "SELECT COUNT(*) AS total FROM issues WHERE book_id = %s",
            (book_id,)
        )
        issue_count = cursor.fetchone()["total"]
        if issue_count > 0:
            print("Cannot delete book!")
            print("This book has borrowing history.")
            return

        cursor.execute(
            "SELECT * FROM books WHERE book_id = %s",
            (book_id,)
        )
        book = cursor.fetchone()
        if book is None:
            print("Book not found!")
            return
        borrowed = book["total_copies"] - book["available_copies"]
        if borrowed > 0:
            print("Cannot delete! Some copies are currently issued.")
            return
        confirm = input(
            f"Are you sure you want to delete '{book['title']}'? (yes/no): "
        ).strip().lower()
        if confirm != "yes":
            print("Deletion cancelled.")
            return
        cursor.execute(
            "DELETE FROM books WHERE book_id = %s",
            (book_id,)
        )
        conn.commit()
        print("Book deleted successfully!")
    except Exception as error:
        conn.rollback()
        print("Database Error:", error)
    finally:
        cursor.close()
        conn.close()

def add_member():
    member_id = input("Enter Member ID: ").strip()
    name = input("Enter Member Name: ").strip()
    department = input("Enter Department: ").strip()
    if not member_id or not name or not department:
        print("All fields are required!")
        return
    conn = get_connection()
    if conn is None:
        return
    cursor = conn.cursor()
    try:
        query = """
        INSERT INTO members (member_id, name, department)
        VALUES (%s, %s, %s)
        """
        values = (member_id, name, department)
        cursor.execute(query, values)
        conn.commit()
        print("Member added successfully!")
    except Exception as error:
        conn.rollback()
        print("Database Error:", error)
    finally:
        cursor.close()
        conn.close()

def view_members():
    conn = get_connection()
    if conn is None:
        return
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute("SELECT * FROM members")
        members = cursor.fetchall()
        if not members:
            print("No Members Available!")
            return
        for member in members:
            print("\nMember ID:", member["member_id"])
            print("Name:", member["name"])
            print("Department:", member["department"])
            print("-----------------------")
    except Exception as error:
        print("Database Error:", error)
    finally:
        cursor.close()
        conn.close()

def search_member():
    search = input("Enter Member ID or Name: ").strip()
    if not search:
        print("Search cannot be empty!")
        return
    conn = get_connection()
    if conn is None:
        return
    cursor = conn.cursor(dictionary=True)
    try:
        query = """
        SELECT * FROM members
        WHERE member_id = %s
        OR name LIKE %s
        """
        cursor.execute(query, (search, "%" + search + "%"))
        members = cursor.fetchall()
        if not members:
            print("Member not found!")
            return
        for member in members:
            print("\nMember Found!")
            print("Member ID:", member["member_id"])
            print("Name:", member["name"])
            print("Department:", member["department"])
            print("-----------------------")
    except Exception as error:
        print("Database Error:", error)
    finally:
        cursor.close()
        conn.close()

def update_member():
    member_id = input("Enter Member ID: ").strip()
    conn = get_connection()
    if conn is None:
        return
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute(
            "SELECT * FROM members WHERE member_id = %s",
            (member_id,)
        )
        member = cursor.fetchone()
        if member is None:
            print("Member not found!")
            return
        print("\nCurrent Details")
        print("Name:", member["name"])
        print("Department:", member["department"])
        new_name = input("Enter New Name: ").strip()
        new_department = input("Enter New Department: ").strip()
        if not new_name or not new_department:
            print("Fields cannot be empty!")
            return
        cursor.execute(
            """
            UPDATE members
            SET name = %s, department = %s
            WHERE member_id = %s
            """,
            (new_name, new_department, member_id)
        )
        conn.commit()
        print("Member updated successfully!")
    except Exception as error:
        conn.rollback()
        print("Database Error:", error)
    finally:
        cursor.close()
        conn.close()


def delete_member():
    member_id = input("Enter Member ID to delete: ").strip()
    if not member_id:
        print("Member ID cannot be empty!")
        return
    conn = get_connection()
    if conn is None:
        return
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute(
            "SELECT * FROM members WHERE member_id = %s",
            (member_id,)
        )
        member = cursor.fetchone()
        if member is None:
            print("Member not found!")
            return
        cursor.execute(
            "SELECT COUNT(*) AS total FROM issues WHERE member_id = %s",
            (member_id,)
        )
        issue_count = cursor.fetchone()["total"]
        if issue_count > 0:
            print("Cannot delete member!")
            print("This member has borrowing history.")
            return
        confirm = input(
            f"Delete member {member['name']}? (yes/no): "
        ).strip().lower()
        if confirm != "yes":
            print("Deletion cancelled!")
            return
        cursor.execute(
            "DELETE FROM members WHERE member_id = %s",
            (member_id,)
        )
        conn.commit()
        print("Member deleted successfully!")
    except Exception as error:
        conn.rollback()
        print("Database Error:", error)
    finally:
        cursor.close()
        conn.close()

def issue_book():
    book_id = input("Enter Book ID: ").strip()
    member_id = input("Enter Member ID: ").strip()
    if not book_id or not member_id:
        print("Book ID and Member ID are required!")
        return
    conn = get_connection()
    if conn is None:
        return
    cursor = conn.cursor(dictionary=True)
    try:
        conn.start_transaction()
        cursor.execute(
            """
            SELECT * FROM books
            WHERE book_id = %s
            FOR UPDATE
            """,
            (book_id,)
        )
        book = cursor.fetchone()
        if book is None:
            raise Exception("Book not found!")
        if book["available_copies"] <= 0:
            raise Exception("No copies available!")
        cursor.execute(
            """
            SELECT * FROM members
            WHERE member_id = %s
            FOR UPDATE
            """,
            (member_id,)
        )
        member = cursor.fetchone()
        if member is None:
            raise Exception("Member not found!")

        cursor.execute(
            """
            SELECT COUNT(*) AS total
            FROM issues
            WHERE member_id = %s
            AND return_date IS NULL
            """,
            (member_id,)
        )
        active_loans = cursor.fetchone()["total"]
        if active_loans >= 3:
            raise Exception("Member already has 3 active loans!")

        cursor.execute(
            """
            INSERT INTO issues
            (book_id, member_id, issue_date, return_date)
            VALUES (%s, %s, %s, NULL)
            """,
            (book_id, member_id, date.today())
        )
        cursor.execute(
            """
            UPDATE books
            SET available_copies = available_copies - 1
            WHERE book_id = %s
            """,
            (book_id,)
        )
        conn.commit()
        print("Book issued successfully!")
        print("Book:", book["title"])
        print("Member:", member["name"])
        print("Issue Date:", date.today())
    except Exception as error:
        conn.rollback()
        print("Issue Failed:", error)
    finally:
        cursor.close()
        conn.close()

def view_issued_books():
    conn = get_connection()
    if conn is None:
        return
    cursor = conn.cursor(dictionary=True)
    try:
        query = """
        SELECT
            i.issue_id,
            i.book_id,
            b.title,
            i.member_id,
            m.name,
            i.issue_date,
            i.return_date
        FROM issues i
        JOIN books b ON i.book_id = b.book_id
        JOIN members m ON i.member_id = m.member_id
        ORDER BY i.issue_id DESC
        """
        cursor.execute(query)
        issues = cursor.fetchall()
        if not issues:
            print("No issue records found!")
            return
        for issue in issues:
            print("\nIssue ID:", issue["issue_id"])
            print("Book ID:", issue["book_id"])
            print("Book Title:", issue["title"])
            print("Member ID:", issue["member_id"])
            print("Member Name:", issue["name"])
            print("Issue Date:", issue["issue_date"])
            if issue["return_date"] is None:
                print("Status: Currently Issued")
            else:
                print("Return Date:", issue["return_date"])
                print("Status: Returned")
            print("---------------------------")
    except Exception as error:
        print("Database Error:", error)
    finally:
        cursor.close()
        conn.close()

def return_book():
    book_id = input("Enter Book ID: ").strip()
    member_id = input("Enter Member ID: ").strip()
    return_string = input(
        "Enter Return Date (DD-MM-YYYY): "
    ).strip()
    if not validate_date(return_string):
        print("Invalid return date!")
        return
    return_date = datetime.strptime(
        return_string, "%d-%m-%Y"
    ).date()
    conn = get_connection()
    if conn is None:
        return
    cursor = conn.cursor(dictionary=True)
    try:
        conn.start_transaction()
        # Find the active issue
        cursor.execute(
            """
            SELECT * FROM issues
            WHERE book_id = %s
            AND member_id = %s
            AND return_date IS NULL
            FOR UPDATE
            """,
            (book_id, member_id)
        )
        issue = cursor.fetchone()
        if issue is None:
            raise Exception("No active issue record found!")
        issue_date = issue["issue_date"]
        if return_date < issue_date:
            raise Exception("Return date cannot be before issue date!")
        # Calculate fine
        fine = calculate_fine(issue_date, return_date)
        if fine is None:
            raise Exception("Unable to calculate fine!")
        # Update issue record
        cursor.execute(
            """
            UPDATE issues
            SET return_date = %s
            WHERE issue_id = %s
            """,
            (return_date, issue["issue_id"])
        )
        # Increase available copies
        cursor.execute(
            """
            UPDATE books
            SET available_copies = available_copies + 1
            WHERE book_id = %s
            """,
            (book_id,)
        )
        conn.commit()
        print("\nBook returned successfully!")
        print("Book ID:", book_id)
        print("Member ID:", member_id)
        print("Issue Date:", issue_date.strftime("%d-%m-%Y"))
        print("Return Date:", return_string)
        print("Fine: Rs.", fine)
    except Exception as error:
        conn.rollback()
        print("Return Failed:", error)
    finally:
        cursor.close()
        conn.close()

def get_active_issues():
    conn = get_connection()
    if conn is None:
        return []
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute(
            """
            SELECT *
            FROM issues
            WHERE return_date IS NULL
            """
        )
        return cursor.fetchall()
    except Exception as error:
        print("Database Error:", error)
        return []
    finally:
        cursor.close()
        conn.close()

def is_leap_year(year):
    if year % 400 == 0:
        return True
    elif year % 100 == 0:
        return False
    elif year % 4 == 0:
        return True
    else:
        return False


def days_in_month(month, year):
    if month == 2:
        if is_leap_year(year):
            return 29
        else:
            return 28
    elif month in [4, 6, 9, 11]:
        return 30
    else:
        return 31

def validate_date(date_string):
    if len(date_string) != 10:
        return False
    if date_string[2] != "-" or date_string[5] != "-":
        return False
    if not (date_string[0:2].isdigit() and
            date_string[3:5].isdigit() and
            date_string[6:10].isdigit()):
        return False
    day = int(date_string[0:2])
    month = int(date_string[3:5])
    year = int(date_string[6:10])
    if year < 1000 or month < 1 or month > 12:
        return False
    if day < 1 or day > days_in_month(month, year):
        return False
    return True


def date_to_days(date_value):
    # Convert MySQL date object into DD-MM-YYYY
    if isinstance(date_value, date):
        date_value = date_value.strftime("%d-%m-%Y")
    parts = date_value.split("-")
    day = int(parts[0])
    month = int(parts[1])
    year = int(parts[2])
    total = 0
    for y in range(1, year):
        if is_leap_year(y):
            total += 366
        else:
            total += 365
    for m in range(1, month):
        total += days_in_month(m, year)
    total += day
    return total

def days_between(start, end):
    # Convert MySQL date objects into strings
    if isinstance(start, date):
        start = start.strftime("%d-%m-%Y")
    if isinstance(end, date):
        end = end.strftime("%d-%m-%Y")
    if not validate_date(start) or not validate_date(end):
        print("Invalid date!")
        return None
    start_days = date_to_days(start)
    end_days = date_to_days(end)
    if end_days < start_days:
        print("End date cannot be before start date!")
        return None
    return end_days - start_days

def calculate_fine(issue_date, return_date):
    borrowed_days = days_between(issue_date, return_date)
    if borrowed_days is None:
        return None
    if borrowed_days <= 14:
        return 0
    fine = (borrowed_days - 14) * 2
    return fine


def overdue_report():
    today_string = input(
        "Enter today's date (DD-MM-YYYY): "
    ).strip()
    if not validate_date(today_string):
        print("Invalid date!")
        return
    today = datetime.strptime(
        today_string, "%d-%m-%Y"
    ).date()
    conn = get_connection()
    if conn is None:
        return
    cursor = conn.cursor(dictionary=True)
    try:
        query = """
        SELECT
            i.issue_id,
            i.book_id,
            b.title,
            i.member_id,
            m.name,
            i.issue_date
        FROM issues i
        JOIN books b ON i.book_id = b.book_id
        JOIN members m ON i.member_id = m.member_id
        WHERE i.return_date IS NULL
        """
        cursor.execute(query)
        records = cursor.fetchall()
        found = False
        print("\n========== OVERDUE BOOKS REPORT ==========")
        for issue in records:
            borrowed_days = days_between(
                issue["issue_date"], today
            )
            if borrowed_days is None:
                print(
                    "Skipping issue with a future issue date:",
                    issue["issue_id"]
                )
                continue
            if borrowed_days <= 14:
                continue
            found = True
            overdue_days = borrowed_days - 14
            fine = calculate_fine(
                issue["issue_date"], today
            )
            print("\nBook ID:", issue["book_id"])
            print("Book Title:", issue["title"])
            print("Member ID:", issue["member_id"])
            print("Member Name:", issue["name"])
            print("Issue Date:", issue["issue_date"])
            print("Borrowed Days:", borrowed_days)
            print("Overdue Days:", overdue_days)
            print("Fine: Rs.", fine)
            print("-----------------------------------")
        if not found:
            print("No overdue books found!")
    except Exception as error:
        print("Database Error:", error)
    finally:
        cursor.close()
        conn.close()

def borrowed_books():
    today = date.today()
    conn = get_connection()
    if conn is None:
        return
    cursor = conn.cursor(dictionary=True)
    try:
        query = """
        SELECT
            i.issue_id,
            i.book_id,
            b.title,
            i.member_id,
            m.name,
            i.issue_date
        FROM issues i
        JOIN books b ON i.book_id = b.book_id
        JOIN members m ON i.member_id = m.member_id
        WHERE i.return_date IS NULL
        ORDER BY i.issue_date
        """
        cursor.execute(query)
        records = cursor.fetchall()
        if not records:
            print("No currently borrowed books!")
            return
        print("\n========== BORROWED BOOKS ==========")
        for issue in records:
            borrowed_days = days_between(
                issue["issue_date"], today
            )
            if borrowed_days is None:
                print("Invalid issue date for:", issue["issue_id"])
                continue
            overdue_days = max(0, borrowed_days - 14)
            fine = calculate_fine(issue["issue_date"], today)
            print("\nBook ID:", issue["book_id"])
            print("Book Title:", issue["title"])
            print("Member ID:", issue["member_id"])
            print("Member Name:", issue["name"])
            print("Issue Date:", issue["issue_date"])
            print("Borrowed Days:", borrowed_days)
            print("Overdue Days:", overdue_days)
            print("Fine: Rs.", fine)
            print("Status: Currently Borrowed")
            print("-------------------------------")
    except Exception as error:
        print("Database Error:", error)
    finally:
        cursor.close()
        conn.close()

def returned_books():
    conn = get_connection()
    if conn is None:
        return
    cursor = conn.cursor(dictionary=True)
    try:
        query = """
        SELECT
            i.issue_id,
            i.book_id,
            b.title,
            i.member_id,
            m.name,
            i.issue_date,
            i.return_date
        FROM issues i
        JOIN books b ON i.book_id = b.book_id
        JOIN members m ON i.member_id = m.member_id
        WHERE i.return_date IS NOT NULL
        ORDER BY i.return_date DESC
        """
        cursor.execute(query)
        records = cursor.fetchall()
        if not records:
            print("No returned books found!")
            return
        print("\n========== RETURNED BOOKS ==========")
        for issue in records:
            print("\nBook ID:", issue["book_id"])
            print("Book Title:", issue["title"])
            print("Member ID:", issue["member_id"])
            print("Member Name:", issue["name"])
            print("Issue Date:", issue["issue_date"])
            print("Return Date:", issue["return_date"])
            print("Status: Returned")
            print("-------------------------------")
    except Exception as error:
        print("Database Error:", error)
    finally:
        cursor.close()
        conn.close()

def main():
    while True:
        print("\n========== LIBRARY MANAGEMENT SYSTEM ==========")
        print("\n--- BOOK MANAGEMENT ---")
        print("1. Add Book")
        print("2. View Books")
        print("3. Search Book")
        print("4. Update Book")
        print("5. Delete Book")
        print("6. Increase Copies")
        print("\n--- MEMBER MANAGEMENT ---")
        print("7. Register Member")
        print("8. View Members")
        print("9. Search Member")
        print("10. Update Member")
        print("11. Delete Member")
        print("\n--- ISSUE AND RETURN ---")
        print("12. Issue Book")
        print("13. View Issued Books")
        print("14. View Borrowed Books")
        print("15. View Returned Books")
        print("16. Return Book")
        print("\n--- REPORTS ---")
        print("17. Overdue Books Report")
        print("\n18. Exit")
        choice = input("\nEnter your choice: ").strip()
        if choice == "1":
            add_book()
        elif choice == "2":
            view_books()
        elif choice == "3":
            search_book()
        elif choice == "4":
            update_book()
        elif choice == "5":
            delete_book()
        elif choice == "6":
            increase_copies()
        elif choice == "7":
            add_member()
        elif choice == "8":
            view_members()
        elif choice == "9":
            search_member()
        elif choice == "10":
            update_member()
        elif choice == "11":
            delete_member()
        elif choice == "12":
            issue_book()
        elif choice == "13":
            view_issued_books()
        elif choice == "14":
            borrowed_books()
        elif choice == "15":
            returned_books()
        elif choice == "16":
            return_book()
        elif choice == "17":
            overdue_report()
        elif choice == "18":
            print("\nThank you for using Library Management System!")
            break
        else:
            print("Invalid choice! Please enter 1-18.")


if __name__ == "__main__":
    main()