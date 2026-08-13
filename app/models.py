"""
app/models.py
SQLAlchemy ORM models for the Guess the Word application.
Tables: User, Word, GameRound, Guess
"""
import json
from datetime import datetime, date as date_type
from app import db


class User(db.Model):
    """
    Represents an application user.
    role can be 'admin' or 'player'.
    """
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(10), nullable=False, default="player")  # 'admin' | 'player'
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Relationship: one user → many game rounds
    game_rounds = db.relationship("GameRound", backref="user", lazy=True)

    def __repr__(self):
        return f"<User {self.username} ({self.role})>"


class Word(db.Model):
    """
    Stores the target words (5-letter, uppercase English words).
    Words can be reused across different users and days.
    """
    __tablename__ = "words"

    id = db.Column(db.Integer, primary_key=True)
    word = db.Column(db.String(5), unique=True, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Relationship: one word → many game rounds
    game_rounds = db.relationship("GameRound", backref="word", lazy=True)

    def __repr__(self):
        return f"<Word {self.word}>"


class GameRound(db.Model):
    """
    Represents a single game round: one player attempting one target word.
    A player can have up to MAX_WORDS_PER_DAY rounds per day.
    """
    __tablename__ = "game_rounds"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    word_id = db.Column(db.Integer, db.ForeignKey("words.id"), nullable=False)

    # Date of the round (used for daily limit tracking)
    date = db.Column(db.Date, nullable=False, default=date_type.today)

    # Whether the round is complete (win or loss)
    is_complete = db.Column(db.Boolean, default=False)

    # Whether the player won this round
    won = db.Column(db.Boolean, default=False)

    # Number of guesses used
    attempts = db.Column(db.Integer, default=0)

    # JSON-serialised list of guess strings in order, e.g. ["APPLE", "BRAVE"]
    guesses_json = db.Column(db.Text, default="[]")

    started_at = db.Column(db.DateTime, default=datetime.utcnow)
    ended_at = db.Column(db.DateTime, nullable=True)

    # Relationship: one round → many guess records
    guess_records = db.relationship("Guess", backref="round", lazy=True,
                                    order_by="Guess.attempt_number")

    # --- Convenience helpers ---

    @property
    def guesses(self):
        """Return the ordered list of guess strings."""
        return json.loads(self.guesses_json or "[]")

    def add_guess(self, guess_word: str):
        """Append a guess word to the persisted JSON list."""
        current = self.guesses
        current.append(guess_word)
        self.guesses_json = json.dumps(current)
        self.attempts = len(current)

    def __repr__(self):
        return f"<GameRound user={self.user_id} word={self.word_id} date={self.date}>"


class Guess(db.Model):
    """
    Detailed record of a single guess within a GameRound.
    Stores the guessed word, the color feedback, and the attempt number.
    """
    __tablename__ = "guesses"

    id = db.Column(db.Integer, primary_key=True)
    round_id = db.Column(db.Integer, db.ForeignKey("game_rounds.id"), nullable=False)
    attempt_number = db.Column(db.Integer, nullable=False)   # 1-based
    guess_word = db.Column(db.String(5), nullable=False)

    # JSON list of per-letter feedback, e.g. [{"letter":"A","color":"green"}, ...]
    feedback_json = db.Column(db.Text, nullable=False)

    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    @property
    def feedback(self):
        """Return the parsed feedback list."""
        return json.loads(self.feedback_json or "[]")

    def __repr__(self):
        return f"<Guess round={self.round_id} attempt={self.attempt_number} word={self.guess_word}>"
