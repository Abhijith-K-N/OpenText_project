"""
app/routes.py
Game blueprint: player dashboard, starting a game, submitting guesses.
"""
import json
from datetime import date as date_type, datetime
from functools import wraps
from flask import (Blueprint, render_template, request,
                   redirect, url_for, session, flash, jsonify, current_app)
from app import db
from app.models import User, Word, GameRound, Guess
from app.game_logic import evaluate_guess, pick_daily_word, validate_guess_input

game_bp = Blueprint("game", __name__)


# ---------------------------------------------------------------------------
# Auth helpers
# ---------------------------------------------------------------------------

def login_required(f):
    """Decorator: redirect to login if there is no active session."""
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in to continue.", "error")
            return redirect(url_for("auth.login"))
        return f(*args, **kwargs)
    return decorated


def player_required(f):
    """Decorator: only allow players (not admins) to access game routes."""
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in to continue.", "error")
            return redirect(url_for("auth.login"))
        if session.get("role") != "player":
            flash("This area is for players only.", "error")
            return redirect(url_for("admin.dashboard"))
        return f(*args, **kwargs)
    return decorated


# ---------------------------------------------------------------------------
# Dashboard
# ---------------------------------------------------------------------------

@game_bp.route("/dashboard")
@player_required
def dashboard():
    """
    Player dashboard: shows today's rounds and how many words remain for the day.
    """
    today = date_type.today()
    max_words = current_app.config["MAX_WORDS_PER_DAY"]

    # All rounds for this user today
    todays_rounds = GameRound.query.filter_by(
        user_id=session["user_id"],
        date=today
    ).all()

    words_used = len(todays_rounds)
    words_remaining = max(0, max_words - words_used)

    # Find any incomplete (active) round
    active_round = next(
        (r for r in todays_rounds if not r.is_complete), None
    )

    return render_template(
        "game/dashboard.html",
        todays_rounds=todays_rounds,
        words_used=words_used,
        words_remaining=words_remaining,
        active_round=active_round,
        today=today,
        max_words=max_words
    )


# ---------------------------------------------------------------------------
# Start a new game round
# ---------------------------------------------------------------------------

@game_bp.route("/game/start", methods=["POST"])
@player_required
def start_game():
    """
    Pick a random word respecting the daily limit and create a new GameRound.
    Redirects to the play page.
    """
    today = date_type.today()
    max_words = current_app.config["MAX_WORDS_PER_DAY"]
    user_id = session["user_id"]

    # Words already used by this player today
    todays_rounds = GameRound.query.filter_by(user_id=user_id, date=today).all()
    used_word_ids = [r.word_id for r in todays_rounds]

    if len(todays_rounds) >= max_words:
        flash("You've reached your daily limit of 3 words. Come back tomorrow!", "info")
        return redirect(url_for("game.dashboard"))

    # Check if there's already an incomplete round — resume it
    active_round = next((r for r in todays_rounds if not r.is_complete), None)
    if active_round:
        return redirect(url_for("game.play", round_id=active_round.id))

    all_word_ids = [w.id for w in Word.query.all()]
    chosen_word_id = pick_daily_word(
        user_id=user_id,
        today=today,
        used_word_ids=used_word_ids,
        all_word_ids=all_word_ids,
        max_words=max_words
    )

    if chosen_word_id is None:
        flash("No new words available today. Try again tomorrow!", "info")
        return redirect(url_for("game.dashboard"))

    new_round = GameRound(
        user_id=user_id,
        word_id=chosen_word_id,
        date=today
    )
    db.session.add(new_round)
    db.session.commit()

    return redirect(url_for("game.play", round_id=new_round.id))


# ---------------------------------------------------------------------------
# Play page
# ---------------------------------------------------------------------------

@game_bp.route("/game/<int:round_id>")
@player_required
def play(round_id):
    """
    Display the Wordle board for an active game round.
    Shows all previous guesses with their colour feedback.
    """
    max_attempts = current_app.config["MAX_ATTEMPTS"]
    user_id = session["user_id"]

    game_round = GameRound.query.filter_by(id=round_id, user_id=user_id).first_or_404()

    # Build the board: list of {guess_word, feedback} for each past guess
    board = []
    for g in game_round.guess_records:
        board.append({
            "guess_word": g.guess_word,
            "feedback": g.feedback
        })

    attempts_left = max_attempts - game_round.attempts

    return render_template(
        "game/play.html",
        game_round=game_round,
        board=board,
        attempts_left=attempts_left,
        max_attempts=max_attempts,
        word_length=current_app.config["WORD_LENGTH"]
    )


# ---------------------------------------------------------------------------
# Submit a guess (AJAX)
# ---------------------------------------------------------------------------

@game_bp.route("/game/<int:round_id>/guess", methods=["POST"])
@player_required
def submit_guess(round_id):
    """
    Receive a guess (JSON body), evaluate it, persist results, and return JSON feedback.
    """
    max_attempts = current_app.config["MAX_ATTEMPTS"]
    word_length = current_app.config["WORD_LENGTH"]
    user_id = session["user_id"]

    game_round = GameRound.query.filter_by(id=round_id, user_id=user_id).first_or_404()

    # Guard: round already finished
    if game_round.is_complete:
        return jsonify({"error": "This round is already complete."}), 400

    data = request.get_json(silent=True) or {}
    raw_guess = data.get("guess", "").strip().upper()

    # Validate the guess format
    error = validate_guess_input(raw_guess, word_length)
    if error:
        return jsonify({"error": error}), 400

    # Evaluate against target
    target = game_round.word.word
    feedback = evaluate_guess(target, raw_guess)

    # Persist the guess
    attempt_number = game_round.attempts + 1
    new_guess = Guess(
        round_id=game_round.id,
        attempt_number=attempt_number,
        guess_word=raw_guess,
        feedback_json=json.dumps(feedback)
    )
    db.session.add(new_guess)

    # Update the round record
    game_round.add_guess(raw_guess)

    won = (raw_guess == target)
    lost = (game_round.attempts >= max_attempts) and not won

    if won or lost:
        game_round.is_complete = True
        game_round.won = won
        game_round.ended_at = datetime.utcnow()

    db.session.commit()

    return jsonify({
        "feedback": feedback,
        "won": won,
        "lost": lost,
        "attempts_used": game_round.attempts,
        "max_attempts": max_attempts,
        "target": target if (won or lost) else None   # reveal word only when round ends
    })


# ---------------------------------------------------------------------------
# End a round explicitly (called by JS after the modal OK click)
# ---------------------------------------------------------------------------

@game_bp.route("/game/<int:round_id>/end", methods=["POST"])
@player_required
def end_round(round_id):
    """
    Mark a round as complete (loss path, in case the player closed without guessing).
    The win path is handled automatically in submit_guess.
    """
    user_id = session["user_id"]
    game_round = GameRound.query.filter_by(id=round_id, user_id=user_id).first_or_404()

    if not game_round.is_complete:
        game_round.is_complete = True
        game_round.won = False
        game_round.ended_at = datetime.utcnow()
        db.session.commit()

    return jsonify({"ok": True})


# ---------------------------------------------------------------------------
# Root redirect
# ---------------------------------------------------------------------------

@game_bp.route("/")
def index():
    """Redirect root URL to login or dashboard depending on session state."""
    if "user_id" in session:
        if session.get("role") == "admin":
            return redirect(url_for("admin.dashboard"))
        return redirect(url_for("game.dashboard"))
    return redirect(url_for("auth.login"))
