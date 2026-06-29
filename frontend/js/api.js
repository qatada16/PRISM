/* api.js — all fetch calls to the backend */
const API = {
  async _json(method, url, body) {
    const opts = { method, headers: {} };
    if (body !== undefined) {
      opts.headers["Content-Type"] = "application/json";
      opts.body = JSON.stringify(body);
    }
    const res = await fetch(url, opts);
    const data = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(data.detail || `Request failed (${res.status})`);
    return data;
  },

  // --- App ---
  analyze: (message) => API._json("POST", "/analyze", { message }),
  history: (params = {}) => {
    const q = new URLSearchParams(
      Object.entries(params).filter(([, v]) => v)
    ).toString();
    return API._json("GET", "/history" + (q ? "?" + q : ""));
  },

  // SSE stream URL builder (consumed by stream.js)
  streamUrl: (message) => "/analyze/stream?message=" + encodeURIComponent(message),

  // --- Admin ---
  catalog: () => API._json("GET", "/admin/api/catalog"),
  getSettings: () => API._json("GET", "/admin/api/settings"),
  saveSettings: (payload) => API._json("PUT", "/admin/api/settings", payload),
  saveCategories: (categories) => API._json("PUT", "/admin/api/categories", { categories }),
  saveKey: (provider, api_key) => API._json("POST", "/admin/api/keys", { provider, api_key }),
  deleteKey: (provider) => API._json("DELETE", "/admin/api/keys/" + provider),
  testConnection: (provider, model, api_key) =>
    API._json("POST", "/admin/api/test", { provider, model, api_key }),
  clearHistory: () => API._json("DELETE", "/admin/api/history"),
  exportUrl: () => "/admin/api/history/export",
};
