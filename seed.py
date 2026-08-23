"""
seed.py
Seed script — run once (or re-run safely) to populate the database with:
  • 20 five-letter English words
  • An admin user (username: Admin1, password: Admin$1)

Usage:
    python seed.py
"""
import os
import sys

# Ensure the project root is on the path so 'app' package is importable
sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))

from app import create_app, db
from app.models import User, Word
# pyrefly: ignore [missing-import]
from werkzeug.security import generate_password_hash

# ---- 20 five-letter English words (uppercase) ----
SEED_WORDS = [
    "APPLE", "BREAD", "CHAIR", "DREAM", "EARTH",
    "FRUIT", "GRAPE", "HOUSE", "LIGHT", "MOUSE",
    "NIGHT", "PAPER", "PLANT", "QUIET", "RIVER",
    "SMILE", "TABLE", "UNDER", "WATER", "WORLD",
]

# ---- Admin credentials ----
ADMIN_USERNAME = "Admin1"
ADMIN_PASSWORD = "Admin$1"    # Meets: uppercase, lowercase, digit, special char ($)


def seed():
    app = create_app()
    with app.app_context():
        # Ensure tables exist
        db.create_all()

        # ---- Seed words ----
        added_words = 0
        for w in SEED_WORDS:
            if not Word.query.filter_by(word=w).first():
                db.session.add(Word(word=w))
                added_words += 1
        print(f"  Words seeded: {added_words} new (skipped {len(SEED_WORDS) - added_words} existing)")

        # ---- Seed admin user ----
        if not User.query.filter_by(username=ADMIN_USERNAME).first():
            admin = User(
                username=ADMIN_USERNAME,
                password_hash=generate_password_hash(ADMIN_PASSWORD),
                role="admin"
            )
            db.session.add(admin)
            print(f"  Admin user created -> username: {ADMIN_USERNAME}  password: {ADMIN_PASSWORD}")
        else:
            print(f"  Admin user '{ADMIN_USERNAME}' already exists - skipped.")

        db.session.commit()
        print("  Seed complete.")


if __name__ == "__main__":
    seed()
