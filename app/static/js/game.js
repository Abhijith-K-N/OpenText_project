/**
 * game.js — Guess the Word
 * Handles: guess submission via fetch, board animation, on-screen keyboard,
 *          keyboard letter colouring, win/loss modal.
 * Globals injected by play.html:
 *   ROUND_ID, MAX_ATTEMPTS, WORD_LENGTH, IS_COMPLETE, BOARD_DATA
 */

"use strict";

// ---- DOM references (set after DOMContentLoaded) ----
let guessInput, submitBtn, errorMsg, board, attemptsUsed;
let currentRowEl  = null;
let roundComplete = IS_COMPLETE;

// Tracks the best color seen for each letter: green > orange > grey
let letterStates = {};
const COLOR_PRIORITY = { green: 3, orange: 2, grey: 1 };


// =========================================================
// Initialisation
// =========================================================
document.addEventListener("DOMContentLoaded", () => {
  guessInput   = document.getElementById("guess-input");
  submitBtn    = document.getElementById("submit-btn");
  errorMsg     = document.getElementById("error-msg");
  board        = document.getElementById("wordle-board");
  attemptsUsed = document.getElementById("attempts-used");
  currentRowEl = document.getElementById("current-row");

  // Pre-colour keyboard from guesses already on the board (resumed game)
  if (typeof BOARD_DATA !== "undefined") {
    BOARD_DATA.forEach(entry => updateKeyboardFromFeedback(entry.feedback));
    updateKeyboard();
  }

  // Wire up on-screen keyboard
  document.querySelectorAll(".key[data-letter]").forEach(key => {
    key.addEventListener("click", () => handleKeyClick(key.dataset.letter));
  });
  const backspaceKey = document.getElementById("key-backspace");
  const enterKey     = document.getElementById("key-enter");
  if (backspaceKey) backspaceKey.addEventListener("click", handleBackspace);
  if (enterKey)     enterKey.addEventListener("click",     submitGuess);

  if (roundComplete) return;   // finished round — nothing else to wire up

  guessInput && guessInput.focus();

  // Physical keyboard: Enter submits
  guessInput && guessInput.addEventListener("keydown", (e) => {
    if (e.key === "Enter") submitGuess();
  });

  // Mirror physical typing into preview tiles
  guessInput && guessInput.addEventListener("input", () => {
    const val = guessInput.value.toUpperCase().replace(/[^A-Z]/g, "").slice(0, WORD_LENGTH);
    guessInput.value = val;
    previewInRow(currentRowEl, val);
  });
});


// =========================================================
// On-screen keyboard handlers
// =========================================================
function handleKeyClick(letter) {
  if (roundComplete || !guessInput) return;
  const current = guessInput.value.toUpperCase().replace(/[^A-Z]/g, "");
  if (current.length < WORD_LENGTH) {
    guessInput.value = current + letter;
    previewInRow(currentRowEl, guessInput.value);
  }
}

function handleBackspace() {
  if (roundComplete || !guessInput) return;
  guessInput.value = guessInput.value.slice(0, -1);
  previewInRow(currentRowEl, guessInput.value);
}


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
        attemptsUsed && (attemptsUsed.textContent = data.attempts_used);

        // Update the keyboard letter colours
        updateKeyboardFromFeedback(data.feedback);
        updateKeyboard();

        if (data.won) {
          roundComplete = true;
          currentRowEl.classList.add("row-win");
          setTimeout(() => showModal(true, data.target), 500);
        } else if (data.lost) {
          roundComplete = true;
          setTimeout(() => showModal(false, data.target), 500);
        } else {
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
  const delay = 80;

  feedback.forEach((fb, i) => {
    setTimeout(() => {
      const tile = tiles[i];
      if (!tile) return;

      tile.style.transition = "none";
      tile.style.transform  = "scaleY(0)";

      requestAnimationFrame(() => {
        requestAnimationFrame(() => {
          tile.textContent = fb.letter;
          tile.className   = `tile tile-${fb.color} tile-flip-${i + 1}`;
          tile.style.transform  = "";
          tile.style.transition = "";
        });
      });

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
    currentRowEl.classList.remove("tile-row-empty");
    currentRowEl.classList.add("tile-row-filled");
  }
  const rows = board.querySelectorAll(".tile-row-empty");
  currentRowEl = rows.length > 0 ? rows[0] : null;
  if (currentRowEl) {
    currentRowEl.id = "current-row";
    currentRowEl.classList.add("tile-row-current");
  }
}


// =========================================================
// Keyboard colour tracking
// =========================================================

/** Update letterStates map from an array of {letter, color} feedback objects.
 *  Green always wins over orange/grey; orange wins over grey. */
function updateKeyboardFromFeedback(feedback) {
  feedback.forEach(fb => {
    const letter      = fb.letter.toUpperCase();
    const newPriority = COLOR_PRIORITY[fb.color]          || 0;
    const curPriority = COLOR_PRIORITY[letterStates[letter]] || 0;
    if (newPriority > curPriority) {
      letterStates[letter] = fb.color;
    }
  });
}

/** Apply current letterStates colours to every key element. */
function updateKeyboard() {
  document.querySelectorAll(".key[data-letter]").forEach(key => {
    const state = letterStates[key.dataset.letter];
    key.classList.remove("key-green", "key-orange", "key-grey");
    if (state) key.classList.add(`key-${state}`);
  });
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

async function handleModalOk() {
  document.getElementById("result-modal").style.display = "none";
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
  document.querySelectorAll(".key").forEach(k => { k.disabled = disabled; });
}
function shakeInput() {
  if (!guessInput) return;
  guessInput.classList.add("tile-bounce");
  setTimeout(() => guessInput.classList.remove("tile-bounce"), 300);
}
