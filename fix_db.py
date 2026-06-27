import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', 'edumind.db')

def migrate():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    try:
        # Force inject the missing type column into the existing quiz table structure
        cursor.execute("ALTER TABLE quizzes ADD COLUMN type TEXT DEFAULT 'MCQ'")
        conn.commit()
        print("Database migration successful: 'type' column added smoothly.")
    except sqlite3.OperationalError as e:
        print(f"Migration Note: {e} (The column might already exist or table is updated.)")
    finally:
        conn.close()

if __name__ == '__main__':
    migrate()