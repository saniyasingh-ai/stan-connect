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
 * @property {string | null} instagram_url
 * @property {string | null} youtube_url
 * @property {string[] | null} other_social_links
 */

/** @typedef {Object} MatchFactorScore
 * @property {number} score
 * @property {number} weight
 * @property {number} weighted_score
 * @property {string} reason
 */

/** @typedef {Object} CreatorMatch
 * @property {Creator} creator
 * @property {number} score
 * @property {"similar" | "complementary"} match_type
 * @property {Record<string, MatchFactorScore>} breakdown
 * @property {string[]} reasons
 */

/** @typedef {"pending" | "accepted" | "rejected"} CollaborationRequestStatus
 */

/** @typedef {Object} CreatorSummary
 * @property {number} id
 * @property {string} name
 * @property {string} username
 * @property {string} city
 * @property {string | null} locality
 * @property {string} niche
 * @property {string} platform
 */

/** @typedef {Object} CollaborationRequest
 * @property {number} id
 * @property {CreatorSummary} sender
 * @property {CreatorSummary} recipient
 * @property {string} message
 * @property {CollaborationRequestStatus} status
 * @property {string} created_at
 * @property {string} updated_at
 * @property {string | null} responded_at
 */

export const API_BASE_URL = (
  import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000"
).replace(/\/$/, "");

async function requestJson(path, { method = "GET", body, signal } = {}) {
  let response;
  try {
    response = await fetch(`${API_BASE_URL}${path}`, {
      method,
      headers: {
        Accept: "application/json",
        ...(body === undefined ? {} : { "Content-Type": "application/json" }),
      },
      body: body === undefined ? undefined : JSON.stringify(body),
      signal,
    });
  } catch (error) {
    if (error.name === "AbortError") throw error;
    throw new Error(`Cannot connect to the Stan Connect API at ${API_BASE_URL}.`);
  }

  if (!response.ok) {
    const errorBody = await response.json().catch(() => null);
    const detail = errorBody?.detail;
    const message = typeof detail === "string"
      ? detail
      : Array.isArray(detail)
        ? detail.map((item) => item.msg).filter(Boolean).join(" ")
        : `The API request failed with status ${response.status}.`;
    const error = new Error(message);
    error.status = response.status;
    throw error;
  }

  return response.json();
}

/** @param {{ signal?: AbortSignal }} [options]
 * @returns {Promise<Creator[]>}
 */
export function fetchCreators({ signal } = {}) {
  return requestJson("/api/creators", { signal });
}

/** @param {number} creatorId
 * @param {{ signal?: AbortSignal }} [options]
 * @returns {Promise<Creator>}
 */
export function fetchCreator(creatorId, { signal } = {}) {
  if (!Number.isInteger(creatorId) || creatorId < 1) {
    throw new TypeError("A valid creator ID is required to fetch a profile.");
  }

  return requestJson(`/api/creators/${creatorId}`, { signal });
}

/** @param {number} creatorId
 * @param {Partial<Creator>} updates
 * @param {{ signal?: AbortSignal }} [options]
 * @returns {Promise<Creator>}
 */
export function patchCreator(creatorId, updates, { signal } = {}) {
  if (!Number.isInteger(creatorId) || creatorId < 1) {
    throw new TypeError("A valid creator ID is required to update a profile.");
  }

  return requestJson(`/api/creators/${creatorId}`, {
    method: "PATCH",
    body: updates,
    signal,
  });
}

/** @param {number} creatorId
 * @param {{ matchType?: "all" | "similar" | "complementary", minScore?: number, limit?: number, signal?: AbortSignal }} [options]
 * @returns {Promise<CreatorMatch[]>}
 */
export function fetchCreatorMatches(
  creatorId,
  { matchType = "all", minScore, limit = 10, signal } = {},
) {
  if (!Number.isInteger(creatorId) || creatorId < 1) {
    throw new TypeError("A valid creator ID is required to fetch matches.");
  }

  const params = new URLSearchParams({
    match_type: matchType,
    limit: String(limit),
  });
  if (Number.isFinite(minScore)) params.set("min_score", String(minScore));

  return requestJson(
    `/api/creators/${creatorId}/matches?${params.toString()}`,
    { signal },
  );
}

/** @param {number} senderId
 * @param {{ recipientId: number, message: string, signal?: AbortSignal }} options
 * @returns {Promise<CollaborationRequest>}
 */
export function sendCollaborationRequest(
  senderId,
  { recipientId, message, signal },
) {
  if (!Number.isInteger(senderId) || senderId < 1) {
    throw new TypeError("A valid sender creator ID is required.");
  }
  if (!Number.isInteger(recipientId) || recipientId < 1) {
    throw new TypeError("A valid recipient creator ID is required.");
  }

  return requestJson(`/api/creators/${senderId}/collaboration-requests`, {
    method: "POST",
    body: { recipient_id: recipientId, message },
    signal,
  });
}

function fetchCollaborationRequests(creatorId, direction, { status, signal } = {}) {
  if (!Number.isInteger(creatorId) || creatorId < 1) {
    throw new TypeError("A valid creator ID is required to fetch requests.");
  }

  const params = new URLSearchParams({ limit: "100" });
  if (status && status !== "all") params.set("status", status);
  return requestJson(
    `/api/creators/${creatorId}/collaboration-requests/${direction}?${params.toString()}`,
    { signal },
  );
}

/** @param {number} creatorId
 * @param {{ status?: CollaborationRequestStatus | "all", signal?: AbortSignal }} [options]
 * @returns {Promise<CollaborationRequest[]>}
 */
export function fetchSentCollaborationRequests(creatorId, options = {}) {
  return fetchCollaborationRequests(creatorId, "sent", options);
}

/** @param {number} creatorId
 * @param {{ status?: CollaborationRequestStatus | "all", signal?: AbortSignal }} [options]
 * @returns {Promise<CollaborationRequest[]>}
 */
export function fetchReceivedCollaborationRequests(creatorId, options = {}) {
  return fetchCollaborationRequests(creatorId, "received", options);
}

/** @param {number} creatorId
 * @param {number} requestId
 * @param {"accept" | "reject"} action
 * @param {{ signal?: AbortSignal }} [options]
 * @returns {Promise<CollaborationRequest>}
 */
export function decideCollaborationRequest(
  creatorId,
  requestId,
  action,
  { signal } = {},
) {
  if (!Number.isInteger(creatorId) || creatorId < 1) {
    throw new TypeError("A valid creator ID is required to respond to a request.");
  }
  if (!Number.isInteger(requestId) || requestId < 1) {
    throw new TypeError("A valid request ID is required.");
  }
  if (action !== "accept" && action !== "reject") {
    throw new TypeError("Request action must be accept or reject.");
  }

  return requestJson(
    `/api/creators/${creatorId}/collaboration-requests/${requestId}/${action}`,
    { method: "POST", signal },
  );
}
