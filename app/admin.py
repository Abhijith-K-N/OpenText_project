"""
app/admin.py
Admin blueprint: dashboard and reporting views.
Only users with role='admin' can access these routes.
"""
from functools import wraps
from datetime import date as date_type, datetime
from flask import (Blueprint, render_template, request,
                   redirect, url_for, session, flash)
from sqlalchemy import func, distinct
from app import db
from app.models import User, GameRound

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


# ---------------------------------------------------------------------------
# Admin-only decorator
# ---------------------------------------------------------------------------

def admin_required(f):
    """Decorator: only allow admin-role users to access the route."""
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in.", "error")
            return redirect(url_for("auth.login"))
        if session.get("role") != "admin":
            flash("Admin access required.", "error")
            return redirect(url_for("game.dashboard"))
        return f(*args, **kwargs)
    return decorated


# ---------------------------------------------------------------------------
# Admin dashboard
# ---------------------------------------------------------------------------

@admin_bp.route("/")
@admin_required
def dashboard():
    """Admin landing page with links to reports."""
    total_players = User.query.filter_by(role="player").count()
    total_rounds = GameRound.query.count()
    total_wins = GameRound.query.filter_by(won=True).count()
    today = date_type.today()
    todays_rounds = GameRound.query.filter_by(date=today).count()

    return render_template(
        "admin/dashboard.html",
        total_players=total_players,
        total_rounds=total_rounds,
        total_wins=total_wins,
        todays_rounds=todays_rounds,
        today=today
    )


# ---------------------------------------------------------------------------
# Daily report
# ---------------------------------------------------------------------------

@admin_bp.route("/daily-report", methods=["GET", "POST"])
@admin_required
def daily_report():
    """
    For a selected date:
      - Number of distinct users who played that day
      - Number of won (correct) rounds that day
    """
    selected_date = None
    report_data = None

    if request.method == "POST":
        date_str = request.form.get("report_date", "").strip()
        try:
            selected_date = date_type.fromisoformat(date_str)
        except ValueError:
            flash("Invalid date format. Use YYYY-MM-DD.", "error")
            return render_template("admin/daily_report.html",
                                   selected_date=None, report_data=None)

        # Count distinct users who played on this date
        distinct_users = db.session.query(
            func.count(distinct(GameRound.user_id))
        ).filter(GameRound.date == selected_date).scalar()

        # Count won rounds on this date
        won_rounds = GameRound.query.filter_by(
            date=selected_date, won=True
        ).count()

        # Total rounds on this date
        total_rounds = GameRound.query.filter_by(date=selected_date).count()

        report_data = {
            "distinct_users": distinct_users,
            "won_rounds": won_rounds,
            "total_rounds": total_rounds,
        }

    return render_template(
        "admin/daily_report.html",
        selected_date=selected_date,
        report_data=report_data
    )


# ---------------------------------------------------------------------------
# Per-user report
# ---------------------------------------------------------------------------

@admin_bp.route("/user-report", methods=["GET", "POST"])
@admin_required
def user_report():
    """
    For a selected user, show a table of:
      date | number of words tried | number of correct (won) guesses
    """
    players = User.query.filter_by(role="player").order_by(User.username).all()
    selected_user = None
    report_rows = []

    if request.method == "POST":
        user_id = request.form.get("user_id", "").strip()
        if not user_id or not user_id.isdigit():
            flash("Please select a valid user.", "error")
            return render_template("admin/user_report.html",
                                   players=players,
                                   selected_user=None,
                                   report_rows=[])

        selected_user = User.query.get(int(user_id))
        if not selected_user:
            flash("User not found.", "error")
            return render_template("admin/user_report.html",
                                   players=players,
                                   selected_user=None,
                                   report_rows=[])

        # Aggregate per date: words tried and wins
        rows = db.session.query(
            GameRound.date,
            func.count(GameRound.id).label("words_tried"),
            func.sum(db.case((GameRound.won == True, 1), else_=0)).label("correct_guesses")
        ).filter(
            GameRound.user_id == selected_user.id
        ).group_by(
            GameRound.date
        ).order_by(
            GameRound.date.desc()
        ).all()

        report_rows = [
            {"date": row.date, "words_tried": row.words_tried,
             "correct_guesses": row.correct_guesses or 0}
            for row in rows
        ]

    return render_template(
        "admin/user_report.html",
        players=players,
        selected_user=selected_user,
        report_rows=report_rows
    )
