"""
Migration: snapshot workout structure onto each session.

Adds session_sets and session_exercises (frozen copies of WorkoutSet/
WorkoutExercise, scoped to one session), and retargets
session_round_checkins from workout_set_id to session_set_id.

Existing sessions never got a snapshot (that concept didn't exist yet), so
this migration backfills one for each of them from that session's live
workout.sets/exercises as they stand today, and remaps existing check-ins
onto the new snapshot sets by matching set order. This is a best-effort
reconstruction, not a time machine - if a workout's sets were edited between
when an old session ran and when this migration runs, the backfilled
snapshot reflects today's structure, not the structure at the time.

Run once from the project root: python migrate_add_session_snapshot.py
"""
import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(__file__), 'data', 'workouts.db')

conn = sqlite3.connect(DB_PATH)
conn.execute("PRAGMA foreign_keys = OFF")
cursor = conn.cursor()

cursor.execute("""
    CREATE TABLE IF NOT EXISTS session_sets (
        id INTEGER NOT NULL PRIMARY KEY,
        session_id INTEGER NOT NULL REFERENCES workout_sessions(id),
        label VARCHAR(50) NOT NULL,
        "order" INTEGER NOT NULL,
        default_rounds INTEGER NOT NULL
    )
""")
print("i  'session_sets' table ready.")

cursor.execute("""
    CREATE TABLE IF NOT EXISTS session_exercises (
        id INTEGER NOT NULL PRIMARY KEY,
        session_set_id INTEGER NOT NULL REFERENCES session_sets(id),
        "order" INTEGER NOT NULL,
        name VARCHAR(150) NOT NULL
    )
""")
print("i  'session_exercises' table ready.")

cursor.execute("PRAGMA table_info(session_round_checkins)")
checkin_columns = [row[1] for row in cursor.fetchall()]

if 'session_set_id' in checkin_columns:
    print("i  session_round_checkins already migrated to session_set_id, skipping.")
    conn.close()
    raise SystemExit(0)

# 1. Backfill a SessionSet/SessionExercise snapshot for every existing
#    session, from that session's live workout, since none of them ever
#    got one. Track old workout_set_id -> new session_set_id per session
#    so existing check-ins can be remapped afterwards.
cursor.execute("SELECT id, workout_id FROM workout_sessions")
sessions = cursor.fetchall()

set_id_map = {}  # (session_id, old_workout_set_id) -> new session_set_id
sessions_backfilled = 0

for session_id, workout_id in sessions:
    cursor.execute(
        'SELECT id, label, "order", default_rounds FROM workout_sets WHERE workout_id = ? ORDER BY "order"',
        (workout_id,),
    )
    workout_sets = cursor.fetchall()
    if not workout_sets:
        continue

    for old_set_id, label, order, default_rounds in workout_sets:
        cursor.execute(
            'INSERT INTO session_sets (session_id, label, "order", default_rounds) VALUES (?, ?, ?, ?)',
            (session_id, label, order, default_rounds),
        )
        new_set_id = cursor.lastrowid
        set_id_map[(session_id, old_set_id)] = new_set_id

        cursor.execute(
            'SELECT "order", name FROM workout_exercises WHERE workout_set_id = ? ORDER BY "order"',
            (old_set_id,),
        )
        for ex_order, ex_name in cursor.fetchall():
            cursor.execute(
                'INSERT INTO session_exercises (session_set_id, "order", name) VALUES (?, ?, ?)',
                (new_set_id, ex_order, ex_name),
            )

    sessions_backfilled += 1

print(f"✅ Backfilled a snapshot for {sessions_backfilled} existing session(s).")

# 2. Recreate session_round_checkins pointed at session_sets instead of
#    workout_sets, remapping existing rows via set_id_map.
cursor.execute("SELECT id, session_id, workout_set_id, round_number, checked_at FROM session_round_checkins")
old_checkins = cursor.fetchall()

cursor.execute("ALTER TABLE session_round_checkins RENAME TO session_round_checkins_old")

cursor.execute("""
    CREATE TABLE session_round_checkins (
        id INTEGER NOT NULL PRIMARY KEY,
        session_id INTEGER NOT NULL REFERENCES workout_sessions(id),
        session_set_id INTEGER NOT NULL REFERENCES session_sets(id),
        round_number INTEGER NOT NULL,
        checked_at DATETIME,
        UNIQUE (session_id, session_set_id, round_number)
    )
""")

remapped, dropped = 0, 0
for _id, session_id, old_set_id, round_number, checked_at in old_checkins:
    new_set_id = set_id_map.get((session_id, old_set_id))
    if new_set_id is None:
        # No corresponding live set to snapshot from (e.g. the set was
        # deleted from the workout since) - can't be remapped, drop it.
        dropped += 1
        continue
    cursor.execute(
        "INSERT INTO session_round_checkins (session_id, session_set_id, round_number, checked_at) "
        "VALUES (?, ?, ?, ?)",
        (session_id, new_set_id, round_number, checked_at),
    )
    remapped += 1

cursor.execute("DROP TABLE session_round_checkins_old")

print(f"✅ Rebuilt session_round_checkins on session_set_id ({remapped} check-in(s) remapped, {dropped} dropped).")

conn.commit()
conn.close()
print("✅ Migration complete.")
