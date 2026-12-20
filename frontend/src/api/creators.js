/** @typedef {Object} Creator
 * @property {number} id
 * @property {string} name
 * @property {string} username
 * @property {string} city
 * @property {string | null} locality
 * @property {string} niche
 * @property {string} platform
 * @property {number} follower_count
 * @property {string} bio
 * @property {string} collaboration_goals
 * @property {string} availability
 * @property {string} content_style
 */
import { getCsrfToken } from "./csrf.js";

export const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000").replace(/\/$/, "");

async function requestJson(path, { method = "GET", body, signal } = {}) {
  const headers = { Accept: "application/json" };
  if (body !== undefined) headers["Content-Type"] = "application/json";
  if (!["GET", "HEAD", "OPTIONS"].includes(method.toUpperCase())) {
    const token = getCsrfToken();
    if (!token) throw new Error("Your security token is missing. Please log in again.");
    headers["X-CSRF-Token"] = token;
  }
  let response;
  try {
    response = await fetch(`${API_BASE_URL}${path}`, {
      method, headers, credentials: "include",
      body: body === undefined ? undefined : JSON.stringify(body), signal,
    });
  } catch (error) {
    if (error.name === "AbortError") throw error;
    throw new Error(`Cannot connect to the Stan Connect API at ${API_BASE_URL}.`);
  }
  if (!response.ok) {
    const errorBody = await response.json().catch(() => null);
    const detail = errorBody?.detail;
    const message = typeof detail === "string" ? detail : Array.isArray(detail)
      ? detail.map((item) => item.msg).filter(Boolean).join(" ")
      : `The API request failed with status ${response.status}.`;
    const error = new Error(message); error.status = response.status; throw error;
  }
  return response.status === 204 ? null : response.json();
}
export function fetchCreators({ signal } = {}) { return requestJson("/api/creators", { signal }); }
export function fetchCreator(id, { signal } = {}) {
  if (!Number.isInteger(id) || id < 1) throw new TypeError("A valid creator ID is required.");
  return requestJson(`/api/creators/${id}`, { signal });
}
export function fetchMyCreatorProfile({ signal } = {}) { return requestJson("/api/creators/me", { signal }); }
export function createMyCreatorProfile(payload) { return requestJson("/api/creators/me", { method: "POST", body: payload }); }
export function patchCreator(id, updates, { signal } = {}) {
  if (!Number.isInteger(id) || id < 1) throw new TypeError("A valid creator ID is required.");
  return requestJson(`/api/creators/${id}`, { method: "PATCH", body: updates, signal });
}
export function fetchCreatorMatches(id, { matchType = "all", minScore, limit = 10, signal } = {}) {
  if (!Number.isInteger(id) || id < 1) throw new TypeError("A valid creator ID is required.");
  const params = new URLSearchParams({ match_type: matchType, limit: String(limit) });
  if (Number.isFinite(minScore)) params.set("min_score", String(minScore));
  return requestJson(`/api/creators/${id}/matches?${params}`, { signal });
}
export function sendCollaborationRequest(senderId, { recipientId, message, signal }) {
  return requestJson(`/api/creators/${senderId}/collaboration-requests`, { method: "POST", body: { recipient_id: recipientId, message }, signal });
}
function fetchCollaborationRequests(id, direction, { status, signal } = {}) {
  const params = new URLSearchParams({ limit: "100" });
  if (status && status !== "all") params.set("status", status);
  return requestJson(`/api/creators/${id}/collaboration-requests/${direction}?${params}`, { signal });
}
export function fetchSentCollaborationRequests(id, options = {}) { return fetchCollaborationRequests(id, "sent", options); }
export function fetchReceivedCollaborationRequests(id, options = {}) { return fetchCollaborationRequests(id, "received", options); }
export function decideCollaborationRequest(id, requestId, action, { signal } = {}) {
  if (!["accept", "reject"].includes(action)) throw new TypeError("Request action must be accept or reject.");
  return requestJson(`/api/creators/${id}/collaboration-requests/${requestId}/${action}`, { method: "POST", signal });
}


export function fetchChatConversations({ signal } = {}) {
  return requestJson("/api/chat/conversations", { signal });
}
export function fetchChatMessages(requestId, { signal } = {}) {
  return requestJson(`/api/chat/conversations/${requestId}/messages`, { signal });
}
export function sendChatMessage(requestId, body) {
  return requestJson(`/api/chat/conversations/${requestId}/messages`, {
    method: "POST", body: { body },
  });
}
