// Thin client for the FastAPI backend. Field names follow
// docs/ai_integration_instructions.md (the frozen contract).

export const API_BASE =
  process.env.NEXT_PUBLIC_API_BASE || "http://127.0.0.1:8000";

async function request(path, options = {}) {
  let res;
  try {
    res = await fetch(`${API_BASE}${path}`, {
      headers: { "Content-Type": "application/json" },
      ...options,
    });
  } catch (networkError) {
    // Backend not running / unreachable.
    return { ok: false, status: 0, data: null, detail: "Cannot reach the API. Is the backend running at " + API_BASE + "?" };
  }
  if (res.status === 204) return { ok: true, status: 204, data: null, detail: null };
  let data = null;
  try {
    data = await res.json();
  } catch (_) {
    data = null;
  }
  const detail = !res.ok && data && typeof data.detail !== "undefined"
    ? (typeof data.detail === "string" ? data.detail : JSON.stringify(data.detail))
    : null;
  return { ok: res.ok, status: res.status, data, detail };
}

export const api = {
  health: () => request("/health"),
  config: () => request("/config"),
  categories: () => request("/categories"),
  interestTags: () => request("/interest-tags"),

  recommend: (body) =>
    request("/recommendations", { method: "POST", body: JSON.stringify(body) }),

  chat: (body) =>
    request("/chat", { method: "POST", body: JSON.stringify(body) }),

  giftMessage: (body) =>
    request("/gift-messages", { method: "POST", body: JSON.stringify(body) }),

  getConsent: (userId) => request(`/users/${userId}/consent`),
  putConsent: (userId, body) =>
    request(`/users/${userId}/consent`, { method: "PUT", body: JSON.stringify(body) }),
  deleteUser: (userId) => request(`/users/${userId}`, { method: "DELETE" }),

  listRecipients: (userId) => request(`/users/${userId}/recipients`),
  createRecipient: (userId, body) =>
    request(`/users/${userId}/recipients`, { method: "POST", body: JSON.stringify(body) }),
  getRecipient: (recipientId) => request(`/recipients/${recipientId}`),
  updateRecipient: (recipientId, body) =>
    request(`/recipients/${recipientId}`, { method: "PUT", body: JSON.stringify(body) }),
  deleteRecipient: (recipientId) =>
    request(`/recipients/${recipientId}`, { method: "DELETE" }),
};
