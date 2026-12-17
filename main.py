def load_books():
    books = []
    try:
        with open("books.txt", "r") as file:
            for line in file:
                line = line.strip()
                if not line:
                    continue
                data = line.split("|")
                book = {
                    "id": data[0],
                    "title": data[1],
                    "author": data[2],
                    "total": int(data[3]),
                    "available": int(data[4])
                }
                books.append(book)
    except FileNotFoundError:
        print("Books file not found. Starting with empty list.")
    return books

def save_books(books):
    with open("books.txt", "w") as file:
        for book in books:
            line = (
                book["id"] + "|" +
                book["title"] + "|" +
                book["author"] + "|" +
                str(book["total"]) + "|" +
                str(book["available"]) + "\n"
            )
            file.write(line)
    print("Books saved successfully!")


def load_members():
    members = []
    try:
        with open("members.txt", "r") as file:
            for line in file:
                line = line.strip()
                if not line:
                    continue
                data = line.split("|")
                member = {
                    "id": data[0],
                    "name": data[1],
                    "department": data[2]
                }
                members.append(member)
    except FileNotFoundError:
        print("Members file not found. Starting with empty list.")
    return members


def save_members(members):
    with open("members.txt", "w") as file:
        for member in members:
            line = (
                member["id"] + "|" +
                member["name"] + "|" +
                member["department"] + "\n"
            )
            file.write(line)
    print("Members saved successfully!")


def load_issues():
    issues = []
    try:
        with open("issues.txt", "r") as file:
            for line in file:
                line = line.strip()
                if not line:
                    continue
                data = line.split("|")
                issue = {
                    "book_id": data[0],
                    "member_id": data[1],
                    "issue_date": data[2],
                    "return_date": data[3]
                }
                issues.append(issue)
    except FileNotFoundError:
        print("Creating new issues file...")
        with open("issues.txt", "w") as file:
            pass
    return issues


def save_issues(issues):
    with open("issues.txt", "w") as file:
        for issue in issues:
            line = (
                issue["book_id"] + "|" +
                issue["member_id"] + "|" +
                issue["issue_date"] + "|" +
                issue["return_date"] + "\n"
            )
            file.write(line)
    print("Issue records saved successfully!")


books = load_books()
if len(books) == 0:
    books = [
    {"id": "BK101", "title": "Wings of Fire", "author": "A P J Abdul Kalam", "total": 3, "available": 3},
    {"id": "BK102", "title": "Python Basics", "author": "John Smith", "total": 5, "available": 5},
    {"id": "BK103", "title": "The Alchemist", "author": "Paulo Coelho", "total": 4, "available": 4},
    {"id": "BK104", "title": "Atomic Habits", "author": "James Clear", "total": 6, "available": 6},
    {"id": "BK105", "title": "Rich Dad Poor Dad", "author": "Robert Kiyosaki", "total": 3, "available": 3},
    {"id": "BK106", "title": "Clean Code", "author": "Robert C Martin", "total": 2, "available": 2},
    {"id": "BK107", "title": "The Psychology of Money", "author": "Morgan Housel", "total": 4, "available": 4},
    {"id": "BK108", "title": "Introduction to Algorithms", "author": "Thomas H Cormen", "total": 2, "available": 2},
    {"id": "BK109", "title": "Think Like a Programmer", "author": "V Anton Spraul", "total": 3, "available": 3},
    {"id": "BK110", "title": "Deep Work", "author": "Cal Newport", "total": 5, "available": 5}
    ]
    save_books(books)


members = load_members()
if len(members) == 0:
    members = [
        {"id": "M101", "name": "Arun", "department": "CSE"},
        {"id": "M102", "name": "Priya", "department": "IT"},
        {"id": "M103", "name": "Karthik", "department": "ECE"},
        {"id": "M104", "name": "Divya", "department": "CSE"},
        {"id": "M105", "name": "Rahul", "department": "MECH"},
        {"id": "M106", "name": "Sneha", "department": "IT"},
        {"id": "M107", "name": "Vignesh", "department": "EEE"},
        {"id": "M108", "name": "Nithya", "department": "CSE"},
        {"id": "M109", "name": "Sanjay", "department": "AIML"},
        {"id": "M110", "name": "Harini", "department": "ECE"}
    ]
    save_members(members)

issues = load_issues()


def view_books(books):
    if len(books) == 0 :
        print("No Books Available")
        return
    for book in books:
            print("\nBook ID:", book["id"])
            print("Title:", book["title"])
            print("Author:", book["author"])
            print("Total Copies:", book["total"])
            print("Available:", book["available"])
            print("Borrowed:", book["total"] - book["available"])
            print("-----------------------")

def add_book(books):
    book_id = input("Enter Book ID: ").strip()
    if book_id == "":
        print("Book ID cannot be empty!")
        return
    for book in books:
        if book["id"] == book_id:
            print("Book ID already exists!")
            return
    title = input("Enter Title: ").strip()
    author = input("Enter Author: ").strip()
    if title == "" or author == "":
        print("Fields cannot be empty!")
        return
    if "|" in book_id or "|" in title or "|" in author:
        print("The | character is not allowed!")
        return
    try:
        total = int(input("Enter Total Number of Copies: "))
        if total <= 0:
            print("Copies must be positive!")
            return
    except ValueError:
        print("Enter a valid number!")
        return
    new_book = {
        "id": book_id,
        "title": title,
        "author": author,
        "total": total,
        "available": total
    }
    books.append(new_book)
    save_books(books)
    print("Book added successfully!")



def search_book(books):
    search = input("Enter title or author: ").strip().lower()
    if search == "":
        print("Search cannot be empty!")
        return
    found = False
    for book in books:
        if (search in book["title"].lower() or
                search in book["author"].lower()):

            print(book)
            found = True
    if not found:
        print("Book not found!")

def update_book(books):
    book_id = input("Enter Book ID: ").strip()
    for book in books:
        if book["id"] == book_id:
            borrowed = book["total"] - book["available"] 
            try:
                new_available = int(
                    input("Enter available copies: ")
                )
                if borrowed > 0:
                    print("Cannot manually update availability while books are issued!")
                    return

                if 0 <= new_available <= book["total"]:
                    book["available"] = new_available
                    save_books(books)
                    print("Book updated successfully!")
                else:
                    print("Invalid number of copies!")
            except ValueError:
                print("Enter a valid number!")
            return
    print("Book not found!")

def increase_copies(books):
    book_id = input("Enter Book ID: ").strip()
    for book in books:
        if book["id"] == book_id:
            try:
                additional = int(
                    input("Enter additional copies: ")
                )
                if additional <= 0:
                    print("Copies must be positive!")
                    return
                book["total"] += additional
                book["available"] += additional
                save_books(books)
                print("Copies increased successfully!")
                print("New Total:", book["total"])
                print("New Available:", book["available"])
            except ValueError:
                print("Enter a valid number!")
            return
    print("Book not found!")


def delete_book(books):
    book_id = input("Enter Book ID: ").strip()
    for book in books:
        if book["id"] == book_id:
            if book["available"] == book["total"]:
                books.remove(book)
                save_books(books)
                print("Book deleted successfully!")
            else:
                print("Book is currently issued, cannot be deleted!")
            return
    print("Book not found!")

def register_member(members):
    member_id = input("Enter Member ID: ").strip()
    if member_id == "":
        print("Member ID cannot be empty!")
        return
    for member in members:
        if member["id"] == member_id:
            print("Member ID already exists!")
            return
    name = input("Enter Member Name: ").strip()
    department = input("Enter Department: ").strip()
    if name == "" or department == "":
        print("Fields cannot be empty!")
        return
    if "|" in member_id or "|" in name or "|" in department:
        print("The | character is not allowed!")
        return
    new_member = {
        "id": member_id,
        "name": name,
        "department": department
    }
    members.append(new_member)
    save_members(members)
    print("Member registered successfully!")

def view_members(members):
    if len(members) == 0:
        print("No members registered!")
        return
    print("\n========== REGISTERED MEMBERS ==========")
    for member in members:
        print("\nMember ID:", member["id"])
        print("Name:", member["name"])
        print("Department:", member["department"])
        print("----------------------------")

def search_member(members):
    search = input("Enter Member ID or Name: ").strip().lower()
    if search == "":
        print("Search cannot be empty!")
        return
    found = False
    for member in members:
        if (search in member["id"].lower() or
                search in member["name"].lower()):
            print("\nMember Found!")
            print("Member ID:", member["id"])
            print("Name:", member["name"])
            print("Department:", member["department"])
            found = True
    if not found:
        print("Member not found!")

def update_member(members):
    member_id = input("Enter Member ID to update: ").strip()
    for member in members:
        if member["id"] == member_id:
            new_name = input("Enter new name: ").strip()
            new_department = input("Enter new department: ").strip()
            if new_name == "" or new_department == "":
                print("Fields cannot be empty!")
                return
            if "|" in new_name or "|" in new_department:
                print("The | character is not allowed!")
                return
            member["name"] = new_name
            member["department"] = new_department
            save_members(members)
            print("Member updated successfully!")
            return
    print("Member not found!")

def delete_member(members, issues):
    member_id = input("Enter Member ID to delete: ").strip()
    for member in members:
        if member["id"] == member_id:
            for issue in issues:
                if (issue["member_id"] == member_id and issue["return_date"] == "-"):
                    print("Cannot delete member!")
                    print("Member has an unreturned book.")
                    return

            members.remove(member)
            save_members(members)
            print("Member deleted successfully!")
            return
    print("Member not found!")

def issue_book(books, members, issues):
    book_id = input("Enter Book ID: ").strip()
    selected_book = None
    for book in books:
        if book["id"] == book_id:
            selected_book = book
            break
    if selected_book is None:
        print("Book not found!")
        return

    if selected_book["available"] <= 0:
        print("Book is currently unavailable!")
        return

    member_id = input("Enter Member ID: ").strip()
    member_exists = False
    for member in members:
        if member["id"] == member_id:
            member_exists = True
            break
    if not member_exists:
        print("Member not found!")
        return

    count = 0
    for issue in issues:
        if (issue["member_id"] == member_id and
                issue["return_date"] == "-"):
            count += 1

    if count >= 3:
        print("Member cannot borrow more than 3 books!")
        return

    issue_date = input("Enter Issue Date (DD-MM-YYYY): ").strip()
    if not validate_date(issue_date) :
        print("Invalid date format!")
        return

    new_issue = {
        "book_id": book_id,
        "member_id": member_id,
        "issue_date": issue_date,
        "return_date": "-"
    }

    issues.append(new_issue)
    selected_book["available"] -= 1
    save_books(books)
    save_issues(issues)

    print("\nBook issued successfully!")
    print("Book ID:", book_id)
    print("Member ID:", member_id)
    print("Issue Date:", issue_date)

def view_issued_books(issues, books, members):
    if len(issues) == 0:
        print("No issue records found!")
        return
    print("\n========== ISSUED BOOKS ==========")
    for issue in issues:
        book_title = "Unknown Book"
        member_name = "Unknown Member"

        for book in books:
            if book["id"] == issue["book_id"]:
                book_title = book["title"]
                break

        for member in members:
            if member["id"] == issue["member_id"]:
                member_name = member["name"]
                break

        print("\nBook ID:", issue["book_id"])
        print("Book Title:", book_title)
        print("Member ID:", issue["member_id"])
        print("Member Name:", member_name)
        print("Issue Date:", issue["issue_date"])

        if issue["return_date"] == "-":
            print("Status: Currently Borrowed")
        else:
            print("Return Date:", issue["return_date"])
            print("Status: Returned")
        print("-------------------------------")

def return_book(books, members, issues):
    book_id = input("Enter Book ID: ").strip()
    member_id = input("Enter Member ID: ").strip()

    selected_issue = None
    for issue in issues:
        if (issue["book_id"] == book_id and
                issue["member_id"] == member_id and
                issue["return_date"] == "-"):
            selected_issue = issue
            break
    if selected_issue is None:
        print("No active issue record found!")
        return

    selected_book = None
    for book in books:
        if book["id"] == book_id:
            selected_book = book
            break
    if selected_book is None:
        print("Book record not found!")
        return

    return_date = input("Enter Return Date (DD-MM-YYYY): ").strip()
    if not validate_date(return_date):
        print("Invalid return date!") 
        return

    fine = calculate_fine(
        selected_issue["issue_date"],
        return_date
    )

    if fine is None:
        print("Unable to calculate fine!")
        return

    selected_issue["return_date"] = return_date
    selected_book["available"] += 1

    save_books(books)
    save_issues(issues)

    print("\nBook returned successfully!")
    print("Book ID:", book_id)
    print("Member ID:", member_id)
    print("Issued Date:",selected_issue["issue_date"])
    print("Return Date:", return_date)
    print("Fine: Rs.", fine)
    print("Available Copies:", selected_book["available"])

def get_active_issues(issues):
    active_issues = []
    for issue in issues:
        if issue["return_date"] == "-":
            active_issues.append(issue)
    return active_issues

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

def validate_date(date):
    if len(date) != 10:
        return False
    if date[2] != "-" or date[5] != "-":
        return False
    if not (date[0:2].isdigit() and
            date[3:5].isdigit() and
            date[6:10].isdigit()):
        return False

    day = int(date[0:2])
    month = int(date[3:5])
    year = int(date[6:10])

    if year < 1 or month < 1 or month > 12:
        return False

    if day < 1 or day > days_in_month(month, year):
        return False

    return True

def date_to_days(date):
    parts = date.split("-")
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

def overdue_report(books, members, issues):
    today = input("Enter today's date (DD-MM-YYYY): ").strip()
    if not validate_date(today):
        print("Invalid date!")
        return
    found = False
    print("\n========== OVERDUE BOOKS REPORT ==========")
    for issue in issues:
        if issue["return_date"] != "-":
            continue
        borrowed_days = days_between(
            issue["issue_date"],
            today
        )
        if borrowed_days is None:
            continue
        if borrowed_days > 14:
            found = True
            fine = calculate_fine(
                issue["issue_date"],
                today
            )
            book_title = "Unknown Book"
            for book in books:
                if book["id"] == issue["book_id"]:
                    book_title = book["title"]
                    break
            member_name = "Unknown Member"
            for member in members:
                if member["id"] == issue["member_id"]:
                    member_name = member["name"]
                    break
            print("\nBook ID:", issue["book_id"])
            print("Book Title:", book_title)
            print("Member ID:", issue["member_id"])
            print("Member Name:", member_name)
            print("Issue Date:", issue["issue_date"])
            print("Borrowed Days:", borrowed_days)
            print("Overdue Days:", borrowed_days - 14)
            print("Fine: Rs.", fine)
            print("-----------------------------------")
    if not found:
        print("No overdue books found!")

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
        print("14. Return Book")
        print("\n--- REPORTS ---")
        print("15. Overdue Books Report")
        print("\n16. Exit")
        choice = input("\nEnter your choice: ").strip()
        if choice == "1":
            add_book(books)
        elif choice == "2":
            view_books(books)
        elif choice == "3":
            search_book(books)
        elif choice == "4":
            update_book(books)
        elif choice == "5":
            delete_book(books)
        elif choice == "6":
            increase_copies(books)
        elif choice == "7":
            register_member(members)
        elif choice == "8":
            view_members(members)
        elif choice == "9":
            search_member(members)
        elif choice == "10":
            update_member(members)
        elif choice == "11":
            delete_member(members, issues)
        elif choice == "12":
            issue_book(books, members, issues)
        elif choice == "13":
            view_issued_books(issues, books, members)
        elif choice == "14":
            return_book(books, members, issues)
        elif choice == "15":
            overdue_report(books, members, issues)
        elif choice == "16":
            print("\nThank you for using Library Management System!")
            break
        else:
            print("Invalid choice! Please enter 1-16.")

main()