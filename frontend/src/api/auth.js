import { API_BASE_URL } from "./creators.js";

function csrfToken() {
  const item = document.cookie.split("; ").find((value) => value.startsWith("stan_csrf="));
  return item ? decodeURIComponent(item.slice("stan_csrf=".length)) : "";
}
async function authRequest(path, { method = "GET", body } = {}) {
  const headers = { Accept: "application/json" };
  if (body !== undefined) headers["Content-Type"] = "application/json";
  if (method === "POST" && path === "/api/auth/logout") {
    const token = csrfToken();
    if (!token) throw new Error("Your security token is missing. Please refresh and try again.");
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
    error.status = response.status; throw error;
  }
  return response.status === 204 ? null : response.json();
}
export const getCurrentUser = () => authRequest("/api/auth/me");
export const loginUser = (credentials) => authRequest("/api/auth/login", { method: "POST", body: credentials });
export const registerUser = (credentials) => authRequest("/api/auth/register", { method: "POST", body: credentials });
export const logoutUser = () => authRequest("/api/auth/logout", { method: "POST" });
