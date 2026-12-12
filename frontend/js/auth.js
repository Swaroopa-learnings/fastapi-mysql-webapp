// Token storage and login redirects. The only file that touches localStorage.
//
// localStorage keeps the token across page reloads and tabs until logout or
// expiry. Any script running on this page could read it, which is why the app
// never inserts untrusted HTML (see textContent in app.js) and tokens are short-lived.

const TOKEN_KEY = "access_token";
const LOGIN_PAGE = "login.html";
const HOME_PAGE = "index.html";

export function getToken() {
  return localStorage.getItem(TOKEN_KEY);
}

export function saveToken(token) {
  localStorage.setItem(TOKEN_KEY, token);
}

export function clearToken() {
  localStorage.removeItem(TOKEN_KEY);
}

// Go to the login page. `reason` shows a message there (e.g. "expired").
// replace() instead of assigning href: the Back button won't return to a page
// the user can't use anymore.
export function goToLogin(reason) {
  window.location.replace(reason ? `${LOGIN_PAGE}?reason=${reason}` : LOGIN_PAGE);
}

export function goHome() {
  window.location.replace(HOME_PAGE);
}

// For protected pages: returns true if there is a token, otherwise redirects.
// Having a token doesn't prove it's still valid; the page checks that with /auth/me.
export function requireLogin() {
  if (getToken()) return true;
  goToLogin();
  return false;
}

export function logout() {
  clearToken();
  goToLogin("logged-out");
}
