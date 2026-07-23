"""
Migration: Add performed_by, energy_level, perceived_difficulty, and comments
columns to workout_sessions table.
Run once from the project root: python migrate_add_session_fields.py
"""
import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(__file__), 'data', 'workouts.db')

conn = sqlite3.connect(DB_PATH)
cursor = conn.cursor()

cursor.execute("PRAGMA table_info(workout_sessions)")
columns = [row[1] for row in cursor.fetchall()]

NEW_COLUMNS = [
    ("performed_by", "VARCHAR(20)"),
    ("energy_level", "INTEGER"),
    ("perceived_difficulty", "INTEGER"),
    ("comments", "TEXT"),
]

for name, col_type in NEW_COLUMNS:
    if name not in columns:
        cursor.execute(f"ALTER TABLE workout_sessions ADD COLUMN {name} {col_type}")
        conn.commit()
        print(f"✅ Added '{name}' column to workout_sessions table.")
    else:
        print(f"ℹ️  '{name}' column already exists, skipping.")

conn.close()
