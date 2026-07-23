"""
Workout Tracker - Configuration
Loads settings from .env; REQUIRE_HTTPS is the single toggle for cookie security.
"""

import os
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = os.path.abspath(os.path.dirname(__file__))


class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY', 'dev-key-change-me')

    SQLALCHEMY_DATABASE_URI = 'sqlite:///' + os.path.join(
        BASE_DIR, '..', 'data', 'workouts.db'
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Shared login password (hashed comparison happens in the login route)
    APP_PASSWORD = os.environ.get('APP_PASSWORD', 'change-me')

    # Single toggle for HTTPS-dependent cookie settings, same pattern as kanban-app
    REQUIRE_HTTPS = os.environ.get('REQUIRE_HTTPS', 'False') == 'True'

    SESSION_COOKIE_SECURE = REQUIRE_HTTPS
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = 'Lax'