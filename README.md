# Library Management System

A simple **console-based Library Management System** developed using core Python. The application helps manage books, library members, book issuing, returns, and overdue fines using text files for permanent data storage.

## Features

### 1. Book Management
- Add new books.
- View all available books.
- Search books by title or author.
- Update available copies.
- Increase total book copies.
- Delete books.
- Prevent deletion of books that are currently issued.

### 2. Member Management
- Register new members.
- View registered members.
- Search members by ID or name.
- Update member details.
- Delete members.
- Prevent deletion of members with unreturned books.

### 3. Issue and Return Management
- Issue books to registered members.
- Check book availability before issuing.
- Limit each member to a maximum of 3 active books.
- Record issue and return dates.
- Automatically update available book copies.
- Display issued and returned book records.

### 4. Fine Calculation
- Borrowing period: 14 days.
- Fine after 14 days: Rs. 2 per additional day.
- Automatically calculate fines during book returns.

### 5. Overdue Report
- Identify books that have exceeded the borrowing period.
- Display member and book details.
- Calculate overdue days and applicable fines.

## Technologies Used

- Python 3
- File Handling
- Lists and Dictionaries
- Functions
- Conditional Statements
- Loops
- Exception Handling
- Manual Date Calculation

No external libraries are required.

## Project Structure

```text
Library-Management-System/
│
├── main.py
├── books.txt
├── members.txt
├── issues.txt
├── README.md
└── sample_run.txt
```

## How to Run

1. Install Python 3.
2. Download or clone this repository.
3. Open the project folder in VS Code or a terminal.
4. Run:

```bash
python main.py
```

The application loads data from the text files. If the book or member files are empty or missing, the program initializes sample records. The issues file is created when it does not exist.

## Data Storage Format

The application uses the pipe (`|`) character to separate fields.

**books.txt**
```text
BookID|Title|Author|TotalCopies|AvailableCopies
```

**members.txt**
```text
MemberID|Name|Department
```

**issues.txt**
```text
BookID|MemberID|IssueDate|ReturnDate
```

A hyphen (`-`) in the return date indicates that the book has not yet been returned.

## Fine Calculation Rules

| Borrowed Duration | Fine |
|---|---:|
| 1–14 days | Rs. 0 |
| 15 days | Rs. 2 |
| 16 days | Rs. 4 |
| 20 days | Rs. 12 |
| 30 days | Rs. 32 |

Dates are entered in `DD-MM-YYYY` format.

## Sample Records

The application includes 10 sample books and 10 sample members for initial testing.

## Project Objective

The objective of this project is to apply fundamental Python programming concepts to build a practical application with persistent file storage, data management, validation, and real-world library operations.

## Future Enhancements

- Book reservation queue.
- Most borrowed books report.
- Improved data validation and error handling.
- Graphical user interface.
- Database integration.

---

**Developed using Python 3**