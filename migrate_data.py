
from db import get_connection
from datetime import datetime


def migrate_books(cursor):

    books = []

    with open("books.txt", "r") as file:
        for line in file:
            data = line.strip().split("|")

            if len(data) != 5:
                raise ValueError("Invalid book record: " + line)

            books.append((
                data[0],
                data[1],
                data[2],
                int(data[3]),
                int(data[4])
            ))

    cursor.executemany(
        """
        INSERT INTO books
        (book_id, title, author, total_copies, available_copies)
        VALUES (%s, %s, %s, %s, %s)
        """,
        books
    )

    print(len(books), "Books migrated successfully!")


def migrate_members(cursor):

    members = []

    with open("members.txt", "r") as file:
        for line in file:
            data = line.strip().split("|")

            if len(data) != 3:
                raise ValueError("Invalid member record: " + line)

            members.append((
                data[0],
                data[1],
                data[2]
            ))

    cursor.executemany(
        """
        INSERT INTO members
        (member_id, name, department)
        VALUES (%s, %s, %s)
        """,
        members
    )

    print(len(members), "Members migrated successfully!")


def migrate_issues(cursor):

    issues = []

    with open("issues.txt", "r") as file:
        for line in file:

            data = line.strip().split("|")

            if len(data) != 4:
                raise ValueError("Invalid issue record: " + line)

            book_id = data[0]
            member_id = data[1]

            issue_date = datetime.strptime(
                data[2], "%d-%m-%Y"
            ).date()

            if data[3] == "-":
                return_date = None
            else:
                return_date = datetime.strptime(
                    data[3], "%d-%m-%Y"
                ).date()

            issues.append((
                book_id,
                member_id,
                issue_date,
                return_date
            ))

    cursor.executemany(
        """
        INSERT INTO issues
        (book_id, member_id, issue_date, return_date)
        VALUES (%s, %s, %s, %s)
        """,
        issues
    )

    print(len(issues), "Issue records migrated successfully!")


def migrate_data():

    conn = get_connection()

    if conn is None:
        print("Database connection failed!")
        return

    cursor = conn.cursor()

    try:

        # Safety check: ensure tables are empty

        for table in ["books", "members", "issues"]:

            cursor.execute(
                f"SELECT COUNT(*) FROM {table}"
            )

            count = cursor.fetchone()[0]

            if count != 0:
                raise Exception(
                    table + " table is not empty!"
                )

        # Start migration

        migrate_books(cursor)

        migrate_members(cursor)

        migrate_issues(cursor)

        # Save all changes

        conn.commit()

        print("\nMigration completed successfully!")

    except Exception as error:

        conn.rollback()

        print("\nMigration failed:", error)
        print("All migration changes rolled back!")

    finally:

        cursor.close()
        conn.close()


if __name__ == "__main__":
    migrate_data()