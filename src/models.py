"""
Workout Tracker - Database Models
Phase 1: Core workout library + execution tracking (no metrics yet)
"""

from datetime import datetime
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


class Workout(db.Model):
    """A workout template, e.g. 'Push + Squat Focus'."""
    __tablename__ = 'workouts'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    equipment_type = db.Column(db.String(20), nullable=False, default='standard')
    # 'standard' = home gym equipment, 'bodyweight' = no equipment needed
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    archived = db.Column(db.Boolean, default=False)  # soft delete

    sets = db.relationship(
        'WorkoutSet',
        backref='workout',
        order_by='WorkoutSet.order',
        cascade='all, delete-orphan'
    )
    sessions = db.relationship(
        'WorkoutSession',
        backref='workout',
        cascade='all, delete-orphan'
    )

    def __repr__(self):
        return f'<Workout {self.name}>'


class WorkoutSet(db.Model):
    """A set within a workout, e.g. 'Set A'. Holds 3 exercises + a default round count."""
    __tablename__ = 'workout_sets'

    id = db.Column(db.Integer, primary_key=True)
    workout_id = db.Column(db.Integer, db.ForeignKey('workouts.id'), nullable=False)
    label = db.Column(db.String(50), nullable=False)  # "Set A", "Set B"
    order = db.Column(db.Integer, nullable=False, default=0)
    default_rounds = db.Column(db.Integer, nullable=False, default=3)

    exercises = db.relationship(
        'WorkoutExercise',
        backref='workout_set',
        order_by='WorkoutExercise.order',
        cascade='all, delete-orphan'
    )

    def __repr__(self):
        return f'<WorkoutSet {self.label} (workout_id={self.workout_id})>'


class WorkoutExercise(db.Model):
    """A single exercise within a set, e.g. 'Squat + Curl to Arnold Press'."""
    __tablename__ = 'workout_exercises'

    id = db.Column(db.Integer, primary_key=True)
    workout_set_id = db.Column(db.Integer, db.ForeignKey('workout_sets.id'), nullable=False)
    order = db.Column(db.Integer, nullable=False, default=0)
    name = db.Column(db.String(150), nullable=False)

    def __repr__(self):
        return f'<WorkoutExercise {self.name}>'


class WorkoutSession(db.Model):
    """A single execution/run-through of a workout."""
    __tablename__ = 'workout_sessions'

    id = db.Column(db.Integer, primary_key=True)
    workout_id = db.Column(db.Integer, db.ForeignKey('workouts.id'), nullable=False)
    started_at = db.Column(db.DateTime, default=datetime.utcnow)
    ended_at = db.Column(db.DateTime, nullable=True)

    # Set from the start-of-workout prompt. Expected values: "Graham" or
    # "Emily", but not enforced as a DB-level enum by design.
    performed_by = db.Column(db.String(20), nullable=True)
    energy_level = db.Column(db.Integer, nullable=True)  # 1-5, from the start prompt
    perceived_difficulty = db.Column(db.Integer, nullable=True)  # 1-5, from the wrap-up prompt
    comments = db.Column(db.Text, nullable=True)

    round_checkins = db.relationship(
        'SessionRoundCheckin',
        backref='session',
        order_by='SessionRoundCheckin.checked_at',
        cascade='all, delete-orphan'
    )
    session_sets = db.relationship(
        'SessionSet',
        backref='session',
        order_by='SessionSet.order',
        cascade='all, delete-orphan'
    )

    def __repr__(self):
        return f'<WorkoutSession {self.id} workout_id={self.workout_id}>'


class SessionSet(db.Model):
    """
    A frozen copy of a WorkoutSet, made when the session starts. Execution
    and history read from here, never from the live WorkoutSet - so editing
    a workout's template later can't alter or erase a past session's record.
    """
    __tablename__ = 'session_sets'

    id = db.Column(db.Integer, primary_key=True)
    session_id = db.Column(db.Integer, db.ForeignKey('workout_sessions.id'), nullable=False)
    label = db.Column(db.String(50), nullable=False)
    order = db.Column(db.Integer, nullable=False, default=0)
    default_rounds = db.Column(db.Integer, nullable=False, default=3)

    exercises = db.relationship(
        'SessionExercise',
        backref='session_set',
        order_by='SessionExercise.order',
        cascade='all, delete-orphan'
    )
    round_checkins = db.relationship(
        'SessionRoundCheckin',
        backref='session_set',
        cascade='all, delete-orphan'
    )

    def __repr__(self):
        return f'<SessionSet {self.label} (session_id={self.session_id})>'


class SessionExercise(db.Model):
    """A frozen copy of a WorkoutExercise, scoped to one SessionSet."""
    __tablename__ = 'session_exercises'

    id = db.Column(db.Integer, primary_key=True)
    session_set_id = db.Column(db.Integer, db.ForeignKey('session_sets.id'), nullable=False)
    order = db.Column(db.Integer, nullable=False, default=0)
    name = db.Column(db.String(150), nullable=False)

    def __repr__(self):
        return f'<SessionExercise {self.name}>'


class SessionRoundCheckin(db.Model):
    """
    A single 'round complete' checkbox event during a session.
    Write-once: created when checked, never edited or deleted once the session is logged.
    """
    __tablename__ = 'session_round_checkins'
    __table_args__ = (
        db.UniqueConstraint('session_id', 'session_set_id', 'round_number', name='uq_checkin_once'),
    )

    id = db.Column(db.Integer, primary_key=True)
    session_id = db.Column(db.Integer, db.ForeignKey('workout_sessions.id'), nullable=False)
    session_set_id = db.Column(db.Integer, db.ForeignKey('session_sets.id'), nullable=False)
    round_number = db.Column(db.Integer, nullable=False)  # 1, 2, 3...
    checked_at = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f'<SessionRoundCheckin session={self.session_id} set={self.session_set_id} round={self.round_number}>'