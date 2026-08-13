"""
config.py
Application configuration settings.
"""
import os

class Config:
    """Base configuration class."""

    # Secret key for session signing — override via environment variable in production
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-key-change-in-production")

    # SQLite database stored in the instance folder (excluded from git)
    BASE_DIR = os.path.abspath(os.path.dirname(__file__))
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL",
        f"sqlite:///{os.path.join(BASE_DIR, 'instance', 'wordle.db')}"
    )

    # Disable modification tracking (saves memory)
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Game constants
    MAX_ATTEMPTS = 5          # Guesses per word
    MAX_WORDS_PER_DAY = 3     # Distinct words a player can attempt per day
    WORD_LENGTH = 5           # All target words are 5 letters
