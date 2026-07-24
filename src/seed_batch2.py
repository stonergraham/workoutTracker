"""
Workout Tracker - Seed Batch 2
- Renames the original 4 workouts to use a "NN - Name" numbered prefix
  (leading zero, so string-sorting on Workout.name comes out in order).
- Adds 16 new workouts (05-20) in the same numbered format.
Safe to re-run: renames are idempotent (matched by original name, skipped if
already renamed), and new workouts are skipped if a workout with that exact
name already exists.

Run with: python src/seed_batch2.py
"""

from app import app
from models import db, Workout, WorkoutSet, WorkoutExercise

# ---- Step 1: rename the original 4 ----
RENAMES = {
    "Push + Squat Focus": "01 - Push + Squat Focus",
    "Posterior Chain + Pull Focus": "02 - Posterior Chain + Pull Focus",
    "Stability + Unilateral Control": "03 - Stability + Unilateral Control",
    "Shoulder + Core Integration": "04 - Shoulder + Core Integration",
}

# ---- Step 2: new workouts, 05-20 ----
NEW_WORKOUTS = [
    {
        "name": "05 - Deadlift + Press Power",
        "equipment_type": "standard",
        "sets": [
            {"label": "Set A", "default_rounds": 3, "exercises": [
                "Deadlift + Curl", "TRX Chest Press", "Bicycles",
            ]},
            {"label": "Set B", "default_rounds": 3, "exercises": [
                "Squat + Shoulder Press", "Renegade Rows", "Dead Bugs",
            ]},
        ],
    },
    {
        "name": "06 - Lunge + Chest Focus",
        "equipment_type": "standard",
        "sets": [
            {"label": "Set A", "default_rounds": 3, "exercises": [
                "Lunge + Curl", "Chest Press (neutral) + Glute Bridge", "Mountain Climbers (straight)",
            ]},
            {"label": "Set B", "default_rounds": 3, "exercises": [
                "Lateral Lunge + Shoulder Press", "Pushups", "Plank-Pike Reach",
            ]},
        ],
    },
    {
        "name": "07 - Full Body Power Flow",
        "equipment_type": "standard",
        "sets": [
            {"label": "Set A", "default_rounds": 3, "exercises": [
                "Squat with Knee Drive", "Chest Press (wide) + Single-Leg Glute Bridge", "Tuck Ups",
            ]},
            {"label": "Set B", "default_rounds": 3, "exercises": [
                "Single-Leg Deadlift + Curl", "TRX Chest Press", "Bicycles",
            ]},
        ],
    },
    {
        "name": "08 - Pull + Core Stability",
        "equipment_type": "standard",
        "sets": [
            {"label": "Set A", "default_rounds": 3, "exercises": [
                "Deadlift + Row", "Pushups with Knee Drive", "Dead Bugs",
            ]},
            {"label": "Set B", "default_rounds": 3, "exercises": [
                "Lunge + Overhead Tricep Extension", "Renegade Rows", "Mountain Climbers (cross-leg)",
            ]},
        ],
    },
    {
        "name": "09 - Arnold Press Squat Circuit",
        "equipment_type": "standard",
        "sets": [
            {"label": "Set A", "default_rounds": 3, "exercises": [
                "Squat + Curl and Arnold Press", "TRX Chest Press", "Plank-Pike Reach",
            ]},
            {"label": "Set B", "default_rounds": 3, "exercises": [
                "Lunge + Curl", "Chest Press (narrow) + Glute Bridge", "Tuck Ups",
            ]},
        ],
    },
    {
        "name": "10 - Unilateral Strength Builder",
        "equipment_type": "standard",
        "sets": [
            {"label": "Set A", "default_rounds": 3, "exercises": [
                "TRX Pistol Squats", "Renegade Rows", "Dead Bugs",
            ]},
            {"label": "Set B", "default_rounds": 3, "exercises": [
                "Single-Leg Deadlift + Curl", "Chest Press + Single-Leg Glute Bridge", "Bicycles",
            ]},
        ],
    },
    {
        "name": "11 - Shoulder Stability Mix",
        "equipment_type": "standard",
        "sets": [
            {"label": "Set A", "default_rounds": 3, "exercises": [
                "Squat + Straight Arm Side Lift", "TRX Chest Press", "Mountain Climbers (side leg)",
            ]},
            {"label": "Set B", "default_rounds": 3, "exercises": [
                "Lateral Lunge + Shoulder Press", "Pushups with Knee Drive", "Plank-Pike Reach",
            ]},
        ],
    },
    {
        "name": "12 - Deadlift + Core Burn",
        "equipment_type": "standard",
        "sets": [
            {"label": "Set A", "default_rounds": 3, "exercises": [
                "Deadlift + Curl", "Chest Press (wide) + Glute Bridge", "Tuck Ups",
            ]},
            {"label": "Set B", "default_rounds": 3, "exercises": [
                "Lunge + Curl", "TRX Chest Press", "Lat Pullover",
            ]},
        ],
    },
    {
        "name": "13 - Renegade Row Circuit",
        "equipment_type": "standard",
        "sets": [
            {"label": "Set A", "default_rounds": 3, "exercises": [
                "Squat + Arnold Press", "Renegade Rows", "Bicycles",
            ]},
            {"label": "Set B", "default_rounds": 3, "exercises": [
                "Lunge + Curl", "Pushups", "Dead Bugs",
            ]},
        ],
    },
    {
        "name": "14 - Full Body Endurance Flow",
        "equipment_type": "standard",
        "sets": [
            {"label": "Set A", "default_rounds": 3, "exercises": [
                "Lunge with Knee Drive", "Chest Press (neutral) + Single-Leg Glute Bridge", "Mountain Climbers (straight)",
            ]},
            {"label": "Set B", "default_rounds": 3, "exercises": [
                "Deadlift + Row", "TRX Chest Press", "Plank-Pike Reach",
            ]},
        ],
    },
    {
        "name": "15 - Press + Pull Balance",
        "equipment_type": "standard",
        "sets": [
            {"label": "Set A", "default_rounds": 3, "exercises": [
                "Squat + Shoulder Press", "Renegade Rows", "Tuck Ups",
            ]},
            {"label": "Set B", "default_rounds": 3, "exercises": [
                "Single-Leg Deadlift + Curl", "Chest Press (wide) + Glute Bridge", "Bicycles",
            ]},
        ],
    },
    {
        "name": "16 - TRX Total Body",
        "equipment_type": "standard",
        "sets": [
            {"label": "Set A", "default_rounds": 3, "exercises": [
                "TRX Pistol Squats", "TRX Chest Press", "Dead Bugs",
            ]},
            {"label": "Set B", "default_rounds": 3, "exercises": [
                "Lateral Lunge + Shoulder Press", "Pushups with Knee Drive", "Lat Pullover",
            ]},
        ],
    },
    {
        "name": "17 - Compound Strength Builder",
        "equipment_type": "standard",
        "sets": [
            {"label": "Set A", "default_rounds": 3, "exercises": [
                "Deadlift + Curl", "Chest Press (narrow) + Glute Bridge", "Plank-Pike Reach",
            ]},
            {"label": "Set B", "default_rounds": 3, "exercises": [
                "Squat + Curl and Arnold Press", "Renegade Rows", "Mountain Climbers (cross-leg)",
            ]},
        ],
    },
    {
        "name": "18 - Core-Focused Full Body",
        "equipment_type": "standard",
        "sets": [
            {"label": "Set A", "default_rounds": 3, "exercises": [
                "Lunge + Overhead Tricep Extension", "Pushups", "Dead Bugs",
            ]},
            {"label": "Set B", "default_rounds": 3, "exercises": [
                "Squat + Straight Arm Front Lift", "TRX Chest Press", "Bicycles",
            ]},
        ],
    },
    {
        "name": "19 - Lower Body Power + Upper Pull",
        "equipment_type": "standard",
        "sets": [
            {"label": "Set A", "default_rounds": 3, "exercises": [
                "Squat with Knee Drive", "TRX Chest Press", "Tuck Ups",
            ]},
            {"label": "Set B", "default_rounds": 3, "exercises": [
                "Single-Leg Deadlift + Curl", "Renegade Rows", "Plank-Pike Reach",
            ]},
        ],
    },
    {
        "name": "20 - Steady Burn Full Body",
        "equipment_type": "standard",
        "sets": [
            {"label": "Set A", "default_rounds": 3, "exercises": [
                "Lateral Lunge + Shoulder Press", "Chest Press (wide) + Single-Leg Glute Bridge", "Mountain Climbers (side leg)",
            ]},
            {"label": "Set B", "default_rounds": 3, "exercises": [
                "Lunge + Curl", "Pushups with Knee Drive", "Dead Bugs",
            ]},
        ],
    },
]


def rename_existing():
    renamed_count = 0
    for old_name, new_name in RENAMES.items():
        workout = Workout.query.filter_by(name=old_name).first()
        if workout:
            workout.name = new_name
            renamed_count += 1
        elif not Workout.query.filter_by(name=new_name).first():
            print(f'  Warning: could not find "{old_name}" to rename, and "{new_name}" does not exist either.')
    db.session.commit()
    print(f"Renamed {renamed_count} existing workout(s).")


def add_new_workouts():
    added_count = 0
    for workout_data in NEW_WORKOUTS:
        if Workout.query.filter_by(name=workout_data["name"]).first():
            continue  # already added, skip

        workout = Workout(
            name=workout_data["name"],
            equipment_type=workout_data["equipment_type"],
        )
        db.session.add(workout)
        db.session.flush()

        for set_order, set_data in enumerate(workout_data["sets"]):
            workout_set = WorkoutSet(
                workout_id=workout.id,
                label=set_data["label"],
                order=set_order,
                default_rounds=set_data["default_rounds"],
            )
            db.session.add(workout_set)
            db.session.flush()

            for ex_order, ex_name in enumerate(set_data["exercises"]):
                db.session.add(WorkoutExercise(
                    workout_set_id=workout_set.id,
                    order=ex_order,
                    name=ex_name,
                ))

        added_count += 1

    db.session.commit()
    print(f"Added {added_count} new workout(s).")


if __name__ == "__main__":
    with app.app_context():
        rename_existing()
        add_new_workouts()
        print(f"Total workouts in database: {Workout.query.count()}")