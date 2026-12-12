// Login page logic.

import * as api from "./api.js";
import { getToken, goHome, saveToken } from "./auth.js";

const form = document.querySelector("#login-form");
const errorBox = document.querySelector("#login-error");
const infoBox = document.querySelector("#login-info");
const submitButton = form.querySelector("button[type=submit]");

// Already have a token? Go straight to the app (it re-checks the token there).
if (getToken()) {
  goHome();
}

// Explain why the user landed here, e.g. login.html?reason=expired
const REASONS = {
  expired: "Your session has expired. Please sign in again.",
  "logged-out": "You have been signed out.",
};
const reason = new URLSearchParams(window.location.search).get("reason");
if (REASONS[reason]) {
  infoBox.textContent = REASONS[reason];
  infoBox.hidden = false;
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  errorBox.hidden = true;
  infoBox.hidden = true;
  submitButton.disabled = true;
  submitButton.textContent = "Signing in…";

  const data = new FormData(form);
  try {
    const result = await api.login(data.get("email").trim(), data.get("password"));
    saveToken(result.access_token);
    goHome();
  } catch (error) {
    errorBox.textContent =
      error instanceof api.ApiError ? error.messages.join(" ") : String(error);
    errorBox.hidden = false;
    form.elements.password.value = "";
    form.elements.password.focus();
  } finally {
    submitButton.disabled = false;
    submitButton.textContent = "Sign in";
  }
});
