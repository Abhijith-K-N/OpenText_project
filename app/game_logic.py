"""
app/game_logic.py
Pure business-logic functions for the Guess the Word game.
No Flask/DB imports — these functions are easily testable in isolation.
"""
import random
from datetime import date as date_type
from typing import List, Dict, Optional


def evaluate_guess(target: str, guess: str) -> List[Dict[str, str]]:
    """
    Compare a guess against the target word using standard Wordle rules.

    Algorithm (two-pass to handle duplicate letters correctly):
      Pass 1 — Mark exact matches as 'green'. Remove those positions from
               further consideration.
      Pass 2 — For remaining letters, check if the letter exists in the
               unmatched letters of the target. If yes → 'orange'. Otherwise → 'grey'.

    Args:
        target: The 5-letter uppercase target word.
        guess:  The 5-letter uppercase guessed word.

    Returns:
        A list of 5 dicts: [{"letter": "A", "color": "green"}, ...]
        Colors: "green" | "orange" | "grey"
    """
    length = len(target)
    result = [None] * length
    target_remaining = list(target)   # Letters in target still available for orange matching
    guess_remaining_idx = []          # Indices of guess letters not yet matched green

    # ---- Pass 1: Exact (green) matches ----
    for i in range(length):
        if guess[i] == target[i]:
            result[i] = {"letter": guess[i], "color": "green"}
            target_remaining[i] = None   # consume this target letter
        else:
            guess_remaining_idx.append(i)

    # ---- Pass 2: Misplaced (orange) or absent (grey) ----
    for i in guess_remaining_idx:
        letter = guess[i]
        if letter in target_remaining:
            result[i] = {"letter": letter, "color": "orange"}
            target_remaining[target_remaining.index(letter)] = None  # consume one occurrence
        else:
            result[i] = {"letter": letter, "color": "grey"}

    return result


def pick_daily_word(user_id: int, today: date_type, used_word_ids: List[int],
                    all_word_ids: List[int], max_words: int) -> Optional[int]:
    """
    Randomly select a word for the player that hasn't been used today.

    Args:
        user_id:      The player's user id (unused here but kept for future logging).
        today:        Today's date (for limit tracking, already filtered by caller).
        used_word_ids: List of word IDs already played by this user today.
        all_word_ids:  All word IDs in the database.
        max_words:    Maximum number of words allowed per day.

    Returns:
        A word ID to play, or None if the daily limit has been reached or
        no unused words are available.
    """
    if len(used_word_ids) >= max_words:
        return None   # Daily limit reached

    available = [wid for wid in all_word_ids if wid not in used_word_ids]
    if not available:
        return None   # All words already played today (shouldn't happen with 20 words)

    return random.choice(available)


def validate_guess_input(guess: str, word_length: int = 5) -> Optional[str]:
    """
    Validate a player's submitted guess string.

    Args:
        guess:       The raw submitted string (already stripped/uppercased by caller).
        word_length: Expected length (default 5).

    Returns:
        An error message string if invalid, or None if the guess is acceptable.
    """
    if len(guess) != word_length:
        return f"Guess must be exactly {word_length} letters long."
    if not guess.isalpha():
        return "Guess must contain only alphabetic letters (A–Z)."
    return None  # Valid


def validate_username(username: str) -> Optional[str]:
    """
    Validate registration username.
    Rules:
      - Minimum 5 characters
      - Must contain at least one uppercase letter
      - Must contain at least one lowercase letter

    Returns:
        Error message or None if valid.
    """
    if len(username) < 5:
        return "Username must be at least 5 characters long."
    if not any(c.isupper() for c in username):
        return "Username must contain at least one uppercase letter."
    if not any(c.islower() for c in username):
        return "Username must contain at least one lowercase letter."
    return None


def validate_password(password: str) -> Optional[str]:
    """
    Validate registration password.
    Rules:
      - Minimum 5 characters
      - Must contain at least one letter
      - Must contain at least one digit (0-9)
      - Must contain at least one special character (any non-alphanumeric character)

    Returns:
        Error message or None if valid.
    """
    if len(password) < 5:
        return "Password must be at least 5 characters long."
    if not any(c.isalpha() for c in password):
        return "Password must contain at least one letter."
    if not any(c.isdigit() for c in password):
        return "Password must contain at least one number."
    if not any(not c.isalnum() for c in password):
        return "Password must contain at least one special character (e.g. !, @, #, $, %, etc.)"
    return None
