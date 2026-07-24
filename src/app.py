"""
Workout Tracker - Main Application
Pass 1: App setup, login/logout routes.
Pass 2: Workout Library routes (list, add, edit, archive).
Pass 3: Workout Execution routes (start session, check round, end session).
"""

import json
from datetime import datetime
from functools import wraps
from types import SimpleNamespace
from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
from werkzeug.security import generate_password_hash, check_password_hash
from sqlalchemy.exc import IntegrityError

from config import Config
from models import (
    db, Workout, WorkoutSet, WorkoutExercise, WorkoutSession,
    SessionSet, SessionExercise, SessionRoundCheckin,
)

app = Flask(__name__)
app.config.from_object(Config)

db.init_app(app)

with app.app_context():
    db.create_all()

# Hash the configured app password once at startup for comparison at login time.
# (APP_PASSWORD in .env is stored as plain text since it's a single shared
# passphrase you set yourself, not a per-user credential; hashing it here
# just avoids comparing plain strings directly in the login route.)
_APP_PASSWORD_HASH = generate_password_hash(
    app.config['APP_PASSWORD'], method='pbkdf2:sha256'
)


def login_required(view):
    """Redirect to login if the session isn't authenticated."""
    @wraps(view)
    def wrapped_view(*args, **kwargs):
        if not session.get('logged_in'):
            return redirect(url_for('login'))
        return view(*args, **kwargs)
    return wrapped_view


# ============================================================================
# AUTHENTICATION ROUTES
# ============================================================================

@app.route('/login', methods=['GET', 'POST'])
def login():
    if session.get('logged_in'):
        return redirect(url_for('dashboard'))

    if request.method == 'POST':
        entered_password = request.form.get('password', '')

        if check_password_hash(_APP_PASSWORD_HASH, entered_password):
            session['logged_in'] = True
            session.permanent = True
            return redirect(url_for('dashboard'))

        flash('Incorrect password', 'error')

    return render_template('login.html')


@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))


# ============================================================================
# DASHBOARD
# ============================================================================

@app.route('/')
@login_required
def dashboard():
    return render_template('dashboard.html')


# ============================================================================
# WORKOUT LIBRARY ROUTES
# ============================================================================

@app.route('/workouts')
@login_required
def workout_list():
    equipment_filter = request.args.get('equipment_type')  # 'standard', 'bodyweight', or None

    query = Workout.query.filter_by(archived=False)
    if equipment_filter:
        query = query.filter_by(equipment_type=equipment_filter)

    workouts = query.order_by(Workout.name).all()
    return render_template('workout_list.html', workouts=workouts, equipment_filter=equipment_filter)


@app.route('/workouts/new', methods=['GET', 'POST'])
@login_required
def workout_new():
    if request.method == 'POST':
        _save_workout_from_form()
        return redirect(url_for('workout_list'))

    return render_template('workout_form.html', workout=None)


@app.route('/workouts/<int:workout_id>/edit', methods=['GET', 'POST'])
@login_required
def workout_edit(workout_id):
    workout = db.session.get(Workout, workout_id)
    if workout is None or workout.archived:
        flash('Workout not found', 'error')
        return redirect(url_for('workout_list'))

    if request.method == 'POST':
        _save_workout_from_form(workout=workout)
        return redirect(url_for('workout_list'))

    return render_template('workout_form.html', workout=workout)


@app.route('/workouts/<int:workout_id>/archive', methods=['POST'])
@login_required
def workout_archive(workout_id):
    workout = db.session.get(Workout, workout_id)
    if workout is None:
        flash('Workout not found', 'error')
        return redirect(url_for('workout_list'))

    workout.archived = True
    db.session.commit()
    flash(f'"{workout.name}" archived', 'success')
    return redirect(url_for('workout_list'))


def _save_workout_from_form(workout=None):
    """
    Shared create/update logic for the workout editor.
    Expects: name, equipment_type, and a 'sets_json' hidden field built by the
    editor's JS, structured as:
    [{"label": "Set A", "default_rounds": 3, "exercises": ["...", "...", "..."]}, ...]
    """
    name = request.form.get('name', '').strip()
    equipment_type = request.form.get('equipment_type', 'standard')
    sets_data = json.loads(request.form.get('sets_json', '[]'))

    if workout is None:
        workout = Workout(name=name, equipment_type=equipment_type)
        db.session.add(workout)
    else:
        workout.name = name
        workout.equipment_type = equipment_type
        # Clear existing sets/exercises; cascade handles orphaned exercises
        for existing_set in list(workout.sets):
            db.session.delete(existing_set)
        db.session.flush()

    db.session.flush()  # ensures workout.id exists for new workouts

    for set_order, set_data in enumerate(sets_data):
        workout_set = WorkoutSet(
            workout_id=workout.id,
            label=set_data.get('label', f'Set {set_order + 1}'),
            order=set_order,
            default_rounds=int(set_data.get('default_rounds', 3)),
        )
        db.session.add(workout_set)
        db.session.flush()

        for ex_order, ex_name in enumerate(set_data.get('exercises', [])):
            if not ex_name.strip():
                continue
            db.session.add(WorkoutExercise(
                workout_set_id=workout_set.id,
                order=ex_order,
                name=ex_name.strip(),
            ))

    db.session.commit()
    flash(f'"{workout.name}" saved', 'success')


# ============================================================================
# WORKOUT EXECUTION ROUTES
# ============================================================================

def _parse_1_to_5(raw):
    """Parse a '1'-'5' form value; returns None for missing/invalid input."""
    if not raw:
        return None
    try:
        value = int(raw)
    except ValueError:
        return None
    return value if 1 <= value <= 5 else None


@app.route('/workouts/<int:workout_id>/start-prompt')
@login_required
def workout_start_prompt(workout_id):
    workout = db.session.get(Workout, workout_id)
    if workout is None:
        flash('Workout not found', 'error')
        return redirect(url_for('workout_list'))

    return render_template('start_prompt.html', workout=workout)


@app.route('/workouts/<int:workout_id>/start', methods=['POST'])
@login_required
def workout_start(workout_id):
    workout = db.session.get(Workout, workout_id)
    if workout is None:
        flash('Workout not found', 'error')
        return redirect(url_for('workout_list'))

    new_session = WorkoutSession(
        workout_id=workout.id,
        started_at=datetime.utcnow(),
        performed_by=request.form.get('performed_by') or None,
        energy_level=_parse_1_to_5(request.form.get('energy_level')),
    )
    db.session.add(new_session)
    db.session.flush()  # ensures new_session.id exists for the snapshot below

    # Freeze the workout's current structure onto the session. From here on,
    # execution and history read only this copy - editing the live workout
    # template later has no effect on it.
    for workout_set in workout.sets:
        session_set = SessionSet(
            session_id=new_session.id,
            label=workout_set.label,
            order=workout_set.order,
            default_rounds=workout_set.default_rounds,
        )
        db.session.add(session_set)
        db.session.flush()

        for exercise in workout_set.exercises:
            db.session.add(SessionExercise(
                session_set_id=session_set.id,
                order=exercise.order,
                name=exercise.name,
            ))

    db.session.commit()

    return redirect(url_for('session_execute', session_id=new_session.id))


@app.route('/session/<int:session_id>')
@login_required
def session_execute(session_id):
    workout_session = db.session.get(WorkoutSession, session_id)
    if workout_session is None:
        flash('Session not found', 'error')
        return redirect(url_for('workout_list'))

    if workout_session.ended_at is not None:
        flash('That workout has already ended', 'error')
        return redirect(url_for('dashboard'))

    # Build a quick lookup of which rounds are already checked, per set
    checked_rounds = {}
    for checkin in workout_session.round_checkins:
        checked_rounds.setdefault(checkin.session_set_id, []).append(checkin.round_number)

    # session_execute.html expects a `workout` with .name and .sets (each set
    # with .label/.id/.default_rounds/.exercises[].name) - hand it the
    # session's own frozen snapshot instead of the live workout, unchanged
    # shape, so the template needs no edits.
    workout_view = SimpleNamespace(
        name=workout_session.workout.name,
        sets=workout_session.session_sets,
    )

    return render_template(
        'session_execute.html',
        workout_session=workout_session,
        workout=workout_view,
        checked_rounds=checked_rounds,
    )


@app.route('/session/<int:session_id>/checkin', methods=['POST'])
@login_required
def session_checkin(session_id):
    """
    XHR endpoint (called from the execution page's JS) to record a round
    checkbox event. Write-once: no corresponding delete/edit endpoint.

    The JSON payload key is still `workout_set_id` on the wire (the page's
    XHR/JS is untouched here) - it actually carries a SessionSet id now,
    since data-set-id in the template is rendered from the session's own
    snapshot sets, not the live WorkoutSet rows.
    """
    workout_session = db.session.get(WorkoutSession, session_id)
    if workout_session is None:
        return jsonify({'error': 'Session not found'}), 404

    data = request.get_json(force=True)
    session_set_id = data.get('workout_set_id')
    round_number = data.get('round_number')

    if session_set_id is None or round_number is None:
        return jsonify({'error': 'workout_set_id and round_number are required'}), 400

    checkin = SessionRoundCheckin(
        session_id=workout_session.id,
        session_set_id=session_set_id,
        round_number=round_number,
        checked_at=datetime.utcnow(),
    )
    db.session.add(checkin)
    try:
        db.session.commit()
    except IntegrityError:
        # Already checked in (e.g. a retried request) - treat as success, write-once still holds.
        db.session.rollback()
        checkin = SessionRoundCheckin.query.filter_by(
            session_id=workout_session.id,
            session_set_id=session_set_id,
            round_number=round_number,
        ).first()

    return jsonify({
        'success': True,
        'checked_at': checkin.checked_at.isoformat(),
    })


@app.route('/session/<int:session_id>/end', methods=['POST'])
@login_required
def session_end(session_id):
    workout_session = db.session.get(WorkoutSession, session_id)
    if workout_session is None:
        flash('Session not found', 'error')
        return redirect(url_for('workout_list'))

    workout_session.ended_at = datetime.utcnow()
    db.session.commit()

    flash('Workout complete!', 'success')
    return redirect(url_for('session_wrap_up', session_id=workout_session.id))


@app.route('/session/<int:session_id>/wrap-up')
@login_required
def session_wrap_up(session_id):
    workout_session = db.session.get(WorkoutSession, session_id)
    if workout_session is None:
        flash('Session not found', 'error')
        return redirect(url_for('workout_list'))

    return render_template('wrap_up.html', workout_session=workout_session)


@app.route('/session/<int:session_id>/wrap-up', methods=['POST'])
@login_required
def session_wrap_up_save(session_id):
    workout_session = db.session.get(WorkoutSession, session_id)
    if workout_session is None:
        flash('Session not found', 'error')
        return redirect(url_for('workout_list'))

    workout_session.perceived_difficulty = _parse_1_to_5(request.form.get('perceived_difficulty'))
    workout_session.comments = request.form.get('comments', '').strip() or None
    db.session.commit()

    return redirect(url_for('dashboard'))


# ============================================================================
# HISTORY
# ============================================================================

def _performed_by_bucket(workout_session):
    return workout_session.performed_by if workout_session.performed_by in ('Graham', 'Emily') else 'Unspecified'


@app.route('/history')
@login_required
def history():
    all_sessions = (
        WorkoutSession.query
        .filter(WorkoutSession.ended_at.isnot(None))
        .order_by(WorkoutSession.started_at.desc())
        .all()
    )

    # Tally always reflects the full unfiltered set, regardless of what's shown below.
    tally = {'Graham': 0, 'Emily': 0, 'Unspecified': 0}
    for s in all_sessions:
        tally[_performed_by_bucket(s)] += 1
    total = len(all_sessions)

    performed_by_filter = request.args.get('performed_by')
    if performed_by_filter not in ('Graham', 'Emily', 'Unspecified'):
        performed_by_filter = None

    sessions = all_sessions if performed_by_filter is None else [
        s for s in all_sessions if _performed_by_bucket(s) == performed_by_filter
    ]

    rows = []
    for s in sessions:
        total_seconds = int((s.ended_at - s.started_at).total_seconds())
        minutes, seconds = divmod(total_seconds, 60)

        rows.append({
            'id': s.id,
            'workout_name': s.workout.name,
            'started_at_display': s.started_at.strftime('%b %-d, %Y, %-I:%M %p'),
            'performed_by': _performed_by_bucket(s),
            'duration_display': f'{minutes}m {seconds}s',
            'perceived_difficulty': s.perceived_difficulty,
            'comments': s.comments,
        })

    return render_template(
        'history.html',
        rows=rows,
        tally=tally,
        total=total,
        performed_by_filter=performed_by_filter,
    )


@app.route('/session/<int:session_id>/delete', methods=['POST'])
@login_required
def session_delete(session_id):
    workout_session = db.session.get(WorkoutSession, session_id)
    if workout_session is None:
        flash('Session not found', 'error')
    else:
        db.session.delete(workout_session)
        db.session.commit()
        flash('Session deleted', 'success')

    performed_by_filter = request.form.get('performed_by_filter')
    if performed_by_filter in ('Graham', 'Emily', 'Unspecified'):
        return redirect(url_for('history', performed_by=performed_by_filter))
    return redirect(url_for('history'))


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=3001, debug=True)