import sqlite3
import json
import os

# Robust absolute path generation pointing directly to your data folder
DB_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data', 'edumind.db')

def get_connection():
    """Establishes a connection to the SQLite database with dictionary-like row access."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    """Creates the production schema tables if they do not exist."""
    conn = get_connection()
    cursor = conn.cursor()
    
    # 1. Master Lessons Table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS lessons (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            topic TEXT NOT NULL,
            summary TEXT NOT NULL,
            key_points TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # 2. Quizzes Table (With specific 'type' column to handle MCQ vs Short text structures)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS quizzes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            lesson_id INTEGER NOT NULL,
            type TEXT NOT NULL,            -- Stores 'MCQ' or 'Short'
            question TEXT NOT NULL,
            options TEXT NOT NULL,         -- JSON formatted string representation array
            correct_answer TEXT NOT NULL,  -- Stores option text or grading rubrics
            FOREIGN KEY (lesson_id) REFERENCES lessons (id) ON DELETE CASCADE
        )
    ''')
    
    # 3. Student Scores Analytics Table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS student_scores (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_name TEXT NOT NULL,
            lesson_id INTEGER NOT NULL,
            score INTEGER NOT NULL,        -- Aggregated absolute marks earned
            total_questions INTEGER NOT NULL, -- Maximum possible calculated marks
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (lesson_id) REFERENCES lessons (id)
        )
    ''')
    
    conn.commit()
    conn.close()

def save_lesson_and_quiz(lesson_data) -> int:
    """Saves an incoming LessonPlan object from the AI Engine directly into database records."""
    conn = get_connection()
    cursor = conn.cursor()
    
    # Insert curriculum overview profile
    cursor.execute(
        "INSERT INTO lessons (topic, summary, key_points) VALUES (?, ?, ?)",
        (
            lesson_data.topic,
            lesson_data.summary,
            json.dumps(lesson_data.key_points)
        )
    )
    lesson_id = cursor.lastrowid
    
    # Loop and batch insert the quiz question models
    for q in lesson_data.quiz_questions:
        cursor.execute(
            "INSERT INTO quizzes (lesson_id, type, question, options, correct_answer) VALUES (?, ?, ?, ?, ?)",
            (
                lesson_id,
                q.get('type', 'MCQ'),
                q['question'],
                json.dumps(q['options']),
                q['correct_answer']
            )
        )
        
    conn.commit()
    conn.close()
    return lesson_id