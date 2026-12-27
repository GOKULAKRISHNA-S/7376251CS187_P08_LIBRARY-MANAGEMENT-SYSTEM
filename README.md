# Library Management System

A **Streamlit + MySQL 8** web application for managing library books, members, circulation (issue & return transactions), overdue fines, and reports. All data is stored exclusively in the existing `library_db` MySQL database—no text files are used for persistence.

## Features

- **Dashboard**: Live SQL-aggregated KPIs, Book Availability donut chart, monthly Circulation Overview, Top 5 Popular Books, Department Distribution, and Recent Activity table.
- **Books**: View, search (case-insensitive title/author), filter, sort, add, update details (locks manual availability edits while copies are borrowed), increase copies, and guarded deletion with confirmation dialog.
- **Members**: View, search (Member ID or Name), filter by department, live active loan count per member, register, edit, and guarded deletion with confirmation dialog.
- **Issue & Return**: Concurrency-safe transactions using `SELECT ... FOR UPDATE`, enforcing max 3 active loans per member, live return fine preview, active issues, issue history, and return history.
- **Reports**: Dedicated **Borrowed Books**, **Returned Books**, and **Overdue Report** pages with search/department/date/status filters, summary KPIs, Plotly charts, and in-memory CSV downloads.
- **Settings**: Database connection diagnostics (without exposing credentials), table counts, cache reset, and active library policy summary.

## Project Structure

```text
├── app.py                   # Streamlit entrypoint, theme & sidebar navigation
├── db.py                    # Compatibility wrapper for main.py CLI
├── main.py                  # Legacy terminal CLI (guarded by __main__)
├── database/
│   ├── connection.py        # Env-based MySQL connection & cleanup context managers
│   └── queries.py           # Parameterized SELECT/DataFrame/transaction helpers
├── services/
│   ├── book_service.py      # Book CRUD & validation
│   ├── member_service.py    # Member CRUD & active loan counts
│   ├── issue_service.py     # Transactional issue/return with FOR UPDATE
│   └── report_service.py    # SQL aggregations & filtered report queries
├── utils/
│   └── fine_calculation.py  # Pure date validation & fine calculation
├── pages/
│   ├── dashboard.py
│   ├── books.py
│   ├── members.py
│   ├── circulation.py
│   ├── borrowed_books.py
│   ├── returned_books.py
│   ├── reports.py
│   └── settings.py
├── .streamlit/config.toml   # UI theme configuration
├── .env.example             # Environment variable template
├── .gitignore               # Ignores .env, db.py, secrets, cache
└── requirements.txt         # Python dependencies
```

## Environment Configuration

1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
2. Copy `.env.example` to `.env` and fill in your MySQL credentials:
   ```env
   DB_HOST=localhost
   DB_PORT=3306
   DB_USER=your_mysql_user
   DB_PASSWORD=your_mysql_password
   DB_NAME=library_db
   ```
   `.env`, `db.py`, and `.streamlit/secrets.toml` are listed in `.gitignore` and must never be committed.

## Running the Application

Start the Streamlit web application:
```bash
python -m streamlit run app.py
```

The legacy terminal interface remains available separately:
```bash
python main.py
```

## Business Rules

- **Borrowing period**: 14 days
- **Overdue fine**: Rs. 2 per additional day (`max(0, borrowed_days - 14) * 2`)
- **Active loan limit**: Maximum 3 active loans per member
- **Deletion protection**: Books and members with borrowing history in `issues` cannot be deleted
- **Transaction safety**: Issue and return writes execute atomically with `SELECT ... FOR UPDATE`, commit on success, and rollback on failure
