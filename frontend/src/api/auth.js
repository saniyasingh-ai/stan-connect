import { API_BASE_URL } from "./creators.js";
import { getCsrfToken, setCsrfToken } from "./csrf.js";

async function authRequest(path, { method = "GET", body } = {}) {
  const headers = { Accept: "application/json" };
  if (body !== undefined) headers["Content-Type"] = "application/json";
  if (method === "POST" && path === "/api/auth/logout") {
    const token = getCsrfToken();
    if (!token) throw new Error("Your security token is missing. Please log in again.");
    headers["X-CSRF-Token"] = token;
  }
  let response;
  try {
    response = await fetch(`${API_BASE_URL}${path}`, {
      method, headers, credentials: "include",
      body: body === undefined ? undefined : JSON.stringify(body),
    });
  } catch { throw new Error("Cannot connect to the Stan Connect API."); }
  if (!response.ok) {
    const data = await response.json().catch(() => null);
    const error = new Error(typeof data?.detail === "string" ? data.detail : `Request failed (${response.status}).`);
    error.status = response.status;
    throw error;
  }
  if (path === "/api/auth/login" || path === "/api/auth/register") {
    setCsrfToken(response.headers.get("X-CSRF-Token"));
  } else if (path === "/api/auth/logout") {
    setCsrfToken("");
  }
  return response.status === 204 ? null : response.json();
}
export const getCurrentUser = () => authRequest("/api/auth/me");
export const loginUser = (credentials) => authRequest("/api/auth/login", { method: "POST", body: credentials });
export const registerUser = (credentials) => authRequest("/api/auth/register", { method: "POST", body: credentials });
export const logoutUser = () => authRequest("/api/auth/logout", { method: "POST" });
