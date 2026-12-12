// API client: the only file that talks to the backend over HTTP.
//
// The rest of the frontend calls these functions and never uses fetch()
// directly, so if a URL or the error format changes, only this file changes.

import { clearToken, getToken, goToLogin } from "./auth.js";
import { API_BASE_URL } from "./config.js";

// An error the UI can show to the user. `messages` is a list of readable strings.
export class ApiError extends Error {
  constructor(status, messages) {
    super(messages.join("; "));
    this.status = status;
    this.messages = messages;
  }
}

// Turn FastAPI's error body into readable messages.
//   422 validation: {"detail": [{"loc": ["body", "price"], "msg": "..."}]}
//   404 / 503:      {"detail": "Product not found"}
function errorMessages(body, status) {
  const detail = body?.detail;
  if (Array.isArray(detail)) {
    return detail.map((err) => {
      const field = err.loc.filter((part) => part !== "body").join(".");
      const msg = err.msg.replace(/^Value error, /, "");
      return field ? `${field}: ${msg}` : msg;
    });
  }
  if (typeof detail === "string") {
    return [detail];
  }
  return [`Request failed (HTTP ${status})`];
}

// `redirectOn401`: normally a 401 means the token is missing, expired or
// invalid, so we clear it and send the user to the login page. The login
// request turns this off: there, 401 just means "wrong email or password".
async function request(path, { method = "GET", body, redirectOn401 = true } = {}) {
  const headers = {};
  const token = getToken();
  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }
  const options = { method, headers };
  if (body !== undefined) {
    headers["Content-Type"] = "application/json";
    options.body = JSON.stringify(body);
  }

  let response;
  try {
    response = await fetch(`${API_BASE_URL}${path}`, options);
  } catch {
    // fetch() only throws when no HTTP response arrived at all: the backend is
    // down, the URL is wrong, or the browser blocked it because of CORS.
    throw new ApiError(0, [
      "Cannot reach the API. Is the backend running, and is this page's address in CORS_ORIGINS?",
    ]);
  }

  if (response.status === 204) {
    return null; // No Content (successful delete)
  }

  const data = await response.json().catch(() => null);
  if (response.status === 401 && redirectOn401) {
    clearToken();
    goToLogin("expired");
  }
  if (!response.ok) {
    throw new ApiError(response.status, errorMessages(data, response.status));
  }
  return data;
}

// ---- Auth ----
export function login(email, password) {
  return request("/auth/login", {
    method: "POST",
    body: { email, password },
    redirectOn401: false,
  });
}

export function getCurrentUser() {
  return request("/auth/me");
}

// ---- Products ----
export function listProducts({ status, limit, offset }) {
  const params = new URLSearchParams({ limit, offset });
  if (status) {
    params.set("status", status);
  }
  return request(`/products?${params}`);
}

export function createProduct(product) {
  return request("/products", { method: "POST", body: product });
}

export function updateProduct(id, changes) {
  return request(`/products/${id}`, { method: "PATCH", body: changes });
}

export function deleteProduct(id) {
  return request(`/products/${id}`, { method: "DELETE" });
}
