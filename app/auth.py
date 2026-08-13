"""
app/auth.py
Authentication blueprint: register, login, logout.
Passwords are hashed with Werkzeug's generate_password_hash / check_password_hash.
"""
from flask import (Blueprint, render_template, request,
                   redirect, url_for, session, flash)
from werkzeug.security import generate_password_hash, check_password_hash
from app import db
from app.models import User
from app.game_logic import validate_username, validate_password

auth_bp = Blueprint("auth", __name__, url_prefix="/auth")


# ---------------------------------------------------------------------------
# Registration
# ---------------------------------------------------------------------------

@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    """
    GET  → Show the registration form.
    POST → Validate input, create the user account, redirect to login.
    """
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "").strip()

        # --- Server-side validation ---
        username_error = validate_username(username)
        password_error = validate_password(password)

        if username_error:
            flash(username_error, "error")
            return render_template("auth/register.html", username=username)
        if password_error:
            flash(password_error, "error")
            return render_template("auth/register.html", username=username)

        # Check for duplicate username (case-insensitive)
        existing = User.query.filter(
            db.func.lower(User.username) == username.lower()
        ).first()
        if existing:
            flash("That username is already taken. Please choose another.", "error")
            return render_template("auth/register.html", username=username)

        # Create user with hashed password
        new_user = User(
            username=username,
            password_hash=generate_password_hash(password),
            role="player"
        )
        db.session.add(new_user)
        db.session.commit()

        flash("Account created! Please log in.", "success")
        return redirect(url_for("auth.login"))

    return render_template("auth/register.html", username="")


# ---------------------------------------------------------------------------
# Login
# ---------------------------------------------------------------------------

@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    """
    GET  → Show the login form.
    POST → Authenticate, set session, redirect based on role.
    """
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "").strip()

        user = User.query.filter_by(username=username).first()

        if not user or not check_password_hash(user.password_hash, password):
            flash("Invalid username or password.", "error")
            return render_template("auth/login.html", username=username)

        # Store user info in server-side session
        session.clear()
        session["user_id"] = user.id
        session["username"] = user.username
        session["role"] = user.role

        if user.role == "admin":
            return redirect(url_for("admin.dashboard"))
        return redirect(url_for("game.dashboard"))

    return render_template("auth/login.html", username="")


# ---------------------------------------------------------------------------
# Logout
# ---------------------------------------------------------------------------

@auth_bp.route("/logout")
def logout():
    """Clear the session and redirect to the login page."""
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("auth.login"))


# ---------------------------------------------------------------------------
# Root redirect
# ---------------------------------------------------------------------------

from flask import Blueprint as _BP  # noqa – already imported above

@auth_bp.route("/")
def index():
    """Redirect root URL to login or dashboard depending on session state."""
    if "user_id" in session:
        if session.get("role") == "admin":
            return redirect(url_for("admin.dashboard"))
        return redirect(url_for("game.dashboard"))
    return redirect(url_for("auth.login"))
