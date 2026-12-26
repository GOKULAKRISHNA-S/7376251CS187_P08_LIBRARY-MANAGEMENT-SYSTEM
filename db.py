
import mysql.connector

def get_connection():

    try:
        conn = mysql.connector.connect(
            host="localhost",
            port=3306,
            user="root",
            password="NewPassword123!",
            database="library_db"
        )

        if conn.is_connected():
            print("MySQL Connected Successfully!")

        return conn

    except mysql.connector.Error as error:
        print("Connection Error:", error)
        return None
