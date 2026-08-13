/**
 * game.js — Guess the Word
 * Handles: guess submission via fetch, board animation, win/loss modal.
 * Expects the following globals injected by play.html:
 *   ROUND_ID, MAX_ATTEMPTS, WORD_LENGTH, IS_COMPLETE
 */

"use strict";

// ---- DOM references (set after DOMContentLoaded) ----
let guessInput, submitBtn, errorMsg, board, attemptsUsed;
let currentRowEl = null;   // The active (current) tile row
let roundComplete = IS_COMPLETE;

// =========================================================
// Initialisation
// =========================================================
document.addEventListener("DOMContentLoaded", () => {
  guessInput    = document.getElementById("guess-input");
  submitBtn     = document.getElementById("submit-btn");
  errorMsg      = document.getElementById("error-msg");
  board         = document.getElementById("wordle-board");
  attemptsUsed  = document.getElementById("attempts-used");
  currentRowEl  = document.getElementById("current-row");

  if (roundComplete) return;  // Page loaded for a finished round — nothing to wire up

  // Focus the input on load
  guessInput && guessInput.focus();

  // Enter key submits
  guessInput && guessInput.addEventListener("keydown", (e) => {
    if (e.key === "Enter") submitGuess();
  });

  // Mirror keypresses into the preview tiles (first empty row)
  guessInput && guessInput.addEventListener("input", () => {
    const val = guessInput.value.toUpperCase().replace(/[^A-Z]/g, "").slice(0, WORD_LENGTH);
    guessInput.value = val;
    previewInRow(currentRowEl, val);
  });
});


// =========================================================
// Preview typed letters in the current empty row
// =========================================================
function previewInRow(rowEl, text) {
  if (!rowEl) return;
  const tiles = rowEl.querySelectorAll(".tile");
  tiles.forEach((tile, i) => {
    const letter = text[i] || "";
    tile.textContent = letter;

    if (letter && tile.textContent !== tile.dataset.prev) {
      tile.classList.add("tile-bounce");
      setTimeout(() => tile.classList.remove("tile-bounce"), 150);
    }
    tile.dataset.prev = letter;
  });
}


// =========================================================
// Submit a guess
// =========================================================
async function submitGuess() {
  if (roundComplete) return;

  const guess = (guessInput.value || "").trim().toUpperCase();

  // Client-side length check (server will validate too)
  if (guess.length !== WORD_LENGTH) {
    showError(`Please enter exactly ${WORD_LENGTH} letters.`);
    shakeInput();
    return;
  }

  hideError();
  disableInput(true);

  try {
    const response = await fetch(`/game/${ROUND_ID}/guess`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ guess })
    });

    const data = await response.json();

    if (!response.ok || data.error) {
      showError(data.error || "Something went wrong. Please try again.");
      disableInput(false);
      guessInput.focus();
      return;
    }

    // ---- Animate the current row with colour feedback ----
    if (currentRowEl) {
      animateRow(currentRowEl, data.feedback, () => {
        // After animation, update UI state
        attemptsUsed && (attemptsUsed.textContent = data.attempts_used);

        if (data.won) {
          roundComplete = true;
          currentRowEl.classList.add("row-win");
          setTimeout(() => showModal(true, data.target), 500);
        } else if (data.lost) {
          roundComplete = true;
          setTimeout(() => showModal(false, data.target), 500);
        } else {
          // Advance to next row
          advanceToNextRow();
          guessInput.value = "";
          previewInRow(currentRowEl, "");
          disableInput(false);
          guessInput && guessInput.focus();
        }
      });
    }

  } catch (err) {
    showError("Network error. Please check your connection.");
    disableInput(false);
  }
}


// =========================================================
// Animate colour tiles in a row (staggered flip)
// =========================================================
function animateRow(rowEl, feedback, onComplete) {
  const tiles = rowEl.querySelectorAll(".tile");
  const delay = 80; // ms between tile flips

  feedback.forEach((fb, i) => {
    setTimeout(() => {
      const tile = tiles[i];
      if (!tile) return;

      // Assign colour class and letter text mid-flip (at scale=0)
      tile.style.transition = "none";
      tile.style.transform = "scaleY(0)";

      requestAnimationFrame(() => {
        requestAnimationFrame(() => {
          tile.textContent = fb.letter;
          tile.className = `tile tile-${fb.color} tile-flip-${i + 1}`;
          tile.style.transform = "";
          tile.style.transition = "";
        });
      });

      // After last tile finishes
      if (i === feedback.length - 1) {
        setTimeout(onComplete, delay + 450);
      }
    }, i * delay);
  });
}


// =========================================================
// Advance the "current row" pointer to the next empty row
// =========================================================
function advanceToNextRow() {
  if (currentRowEl) {
    currentRowEl.removeAttribute("id");
    currentRowEl.classList.remove("tile-row-current");
  }
  // Find the next empty row
  const rows = board.querySelectorAll(".tile-row-empty");
  currentRowEl = rows.length > 1 ? rows[1] : null;
  if (currentRowEl) {
    currentRowEl.id = "current-row";
    currentRowEl.classList.add("tile-row-current");
  }
}


// =========================================================
// Win / Loss modal
// =========================================================
function showModal(won, targetWord) {
  const overlay = document.getElementById("result-modal");
  const icon    = document.getElementById("modal-icon");
  const title   = document.getElementById("modal-title");
  const body    = document.getElementById("modal-body");

  if (won) {
    icon.textContent  = "🎉";
    title.textContent = "Congratulations!";
    body.textContent  = `You guessed "${targetWord}" correctly! Well played!`;
  } else {
    icon.textContent  = "😔";
    title.textContent = "Better luck next time!";
    body.textContent  = `The word was "${targetWord}". Keep practising!`;
  }

  overlay.style.display = "flex";
}


// Called when the user clicks OK in the modal
async function handleModalOk() {
  // Hide modal
  const overlay = document.getElementById("result-modal");
  overlay.style.display = "none";

  // Navigate back to the dashboard
  window.location.href = "/dashboard";
}


// =========================================================
// Helpers
// =========================================================
function showError(msg) {
  if (errorMsg) { errorMsg.textContent = msg; errorMsg.style.display = "block"; }
}
function hideError() {
  if (errorMsg) { errorMsg.textContent = ""; errorMsg.style.display = "none"; }
}
function disableInput(disabled) {
  if (guessInput) guessInput.disabled = disabled;
  if (submitBtn)  submitBtn.disabled  = disabled;
}
function shakeInput() {
  if (!guessInput) return;
  guessInput.classList.add("tile-bounce");
  setTimeout(() => guessInput.classList.remove("tile-bounce"), 300);
}
