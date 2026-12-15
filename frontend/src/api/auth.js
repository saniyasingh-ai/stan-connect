
import { API_BASE_URL } from "./creators.js";

async function authRequest(path, { method = "GET", body } = {}) {
  let response;

  try {
    response = await fetch(`${API_BASE_URL}${path}`, {
      method,
      credentials: "include",
      headers: {
        Accept: "application/json",
        ...(body === undefined
          ? {}
          : { "Content-Type": "application/json" }),
      },
      body: body === undefined ? undefined : JSON.stringify(body),
    });
  } catch {
    throw new Error(
      `Cannot connect to the Stan Connect API at ${API_BASE_URL}.`
    );
  }

  const data = await response.json().catch(() => null);

  if (!response.ok) {
    const message =
      typeof data?.detail === "string"
        ? data.detail
        : response.status === 401
          ? "Invalid email or password."
          : response.status === 409
            ? "An account with this email already exists."
            : "Something went wrong. Please try again.";

    const error = new Error(message);
    error.status = response.status;
    throw error;
  }

  return data;
}

export function registerUser({ email, password }) {
  return authRequest("/api/auth/register", {
    method: "POST",
    body: { email, password },
  });
}

export function loginUser({ email, password }) {
  return authRequest("/api/auth/login", {
    method: "POST",
    body: { email, password },
  });
}

export function logoutUser() {
  return authRequest("/api/auth/logout", {
    method: "POST",
  });
}

export function getCurrentUser() {
  return authRequest("/api/auth/me");
}
