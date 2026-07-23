"""
Workout Tracker - Seed Script
Loads the 4 existing workouts (from prior workout planning) into the database.
Run with: python src/seed.py
"""

from app import app
from models import db, Workout, WorkoutSet, WorkoutExercise

WORKOUTS = [
    {
        "name": "Push + Squat Focus",
        "equipment_type": "standard",
        "sets": [
            {
                "label": "Set A",
                "default_rounds": 3,
                "exercises": [
                    "Squat + Curl to Arnold Press",
                    "Chest Press + Glute Bridge",
                    "Dead Bugs + Lat Pullover",
                ],
            },
            {
                "label": "Set B",
                "default_rounds": 3,
                "exercises": [
                    "Reverse Lunge + Overhead Tricep Extension",
                    "Renegade Rows",
                    "Plank-Pike Reach",
                ],
            },
        ],
    },
    {
        "name": "Posterior Chain + Pull Focus",
        "equipment_type": "standard",
        "sets": [
            {
                "label": "Set A",
                "default_rounds": 3,
                "exercises": [
                    "Deadlift + Row",
                    "TRX Chest Press",
                    "Tuck Ups",
                ],
            },
            {
                "label": "Set B",
                "default_rounds": 3,
                "exercises": [
                    "Single-Leg Deadlift + Curl",
                    "Lateral Lunge + Shoulder Press",
                    "Bicycles",
                ],
            },
        ],
    },
    {
        "name": "Stability + Unilateral Control",
        "equipment_type": "standard",
        "sets": [
            {
                "label": "Set A",
                "default_rounds": 3,
                "exercises": [
                    "TRX Pistol Squats",
                    "Pushups + Knee Drive",
                    "Dead Bugs",
                ],
            },
            {
                "label": "Set B",
                "default_rounds": 3,
                "exercises": [
                    "Reverse Lunge + Curl",
                    "Chest Press + Single-Leg Glute Bridge",
                    "Mountain Climbers (cross-body, slow)",
                ],
            },
        ],
    },
    {
        "name": "Shoulder + Core Integration",
        "equipment_type": "standard",
        "sets": [
            {
                "label": "Set A",
                "default_rounds": 3,
                "exercises": [
                    "Squat + Straight Arm Front Lift",
                    "Renegade Row + Pushup",
                    "Lat Pullover + Glute Bridge",
                ],
            },
            {
                "label": "Set B",
                "default_rounds": 3,
                "exercises": [
                    "Lateral Lunge + Arnold Press",
                    "TRX Chest Press",
                    "Plank-Pike Reach",
                ],
            },
        ],
    },
]


def seed():
    with app.app_context():
        if Workout.query.count() > 0:
            print("Workouts already exist in the database. Skipping seed.")
            print("Delete data/workouts.db first if you want to reseed from scratch.")
            return

        for workout_data in WORKOUTS:
            workout = Workout(
                name=workout_data["name"],
                equipment_type=workout_data["equipment_type"],
            )
            db.session.add(workout)
            db.session.flush()  # get workout.id before creating sets

            for set_order, set_data in enumerate(workout_data["sets"]):
                workout_set = WorkoutSet(
                    workout_id=workout.id,
                    label=set_data["label"],
                    order=set_order,
                    default_rounds=set_data["default_rounds"],
                )
                db.session.add(workout_set)
                db.session.flush()  # get workout_set.id before creating exercises

                for ex_order, ex_name in enumerate(set_data["exercises"]):
                    exercise = WorkoutExercise(
                        workout_set_id=workout_set.id,
                        order=ex_order,
                        name=ex_name,
                    )
                    db.session.add(exercise)

        db.session.commit()
        print(f"Seeded {len(WORKOUTS)} workouts successfully.")


if __name__ == "__main__":
    seed()