const BASE = (import.meta.env.VITE_API_URL || "http://localhost:8000").replace(/\/$/, "");
const TOKEN_KEY = "twiggy.token";

export const tokenStore = {
  get() {
    try {
      return localStorage.getItem(TOKEN_KEY);
    } catch {
      return null;
    }
  },
  set(token) {
    try {
      localStorage.setItem(TOKEN_KEY, token);
    } catch {
      /* storage unavailable: user stays signed in for this tab only */
    }
  },
  clear() {
    try {
      localStorage.removeItem(TOKEN_KEY);
    } catch {
      /* nothing to clear */
    }
  },
};

export class ApiError extends Error {
  constructor(message, status, detail) {
    super(message);
    this.status = status;
    this.code = detail && typeof detail === "object" && !Array.isArray(detail) ? detail.code : undefined;
    this.detail = detail;
  }
}

function messageFrom(detail, status) {
  if (typeof detail === "string") return detail;
  if (detail && typeof detail === "object" && !Array.isArray(detail) && detail.message) return detail.message;
  if (Array.isArray(detail) && detail.length) {
    const d = detail[0];
    const field = Array.isArray(d.loc) ? d.loc.filter((p) => p !== "body").join(" ") : "";
    return field ? `${field}: ${d.msg}` : d.msg;
  }
  return `Request failed (${status})`;
}

async function request(path, { method = "GET", body } = {}) {
  const headers = { Accept: "application/json" };
  const token = tokenStore.get();
  if (token) headers.Authorization = `Bearer ${token}`;
  if (body !== undefined) headers["Content-Type"] = "application/json";

  let res;
  try {
    res = await fetch(`${BASE}${path}`, {
      method,
      headers,
      body: body === undefined ? undefined : JSON.stringify(body),
    });
  } catch {
    throw new ApiError(`Can't reach the Twiggy server at ${BASE}. Is the backend running?`, 0);
  }

  let data = null;
  try {
    data = await res.json();
  } catch {
    /* empty or non-JSON body */
  }
  if (!res.ok) throw new ApiError(messageFrom(data?.detail, res.status), res.status, data?.detail);
  return data;
}

function qs(params = {}) {
  const parts = Object.entries(params)
    .filter(([, v]) => v !== undefined && v !== null && v !== "")
    .map(([k, v]) => `${encodeURIComponent(k)}=${encodeURIComponent(v)}`);
  return parts.length ? `?${parts.join("&")}` : "";
}

export const api = {
  signup: (payload) => request("/api/auth/signup", { method: "POST", body: payload }),
  login: (email, password) =>
    request("/api/auth/login", { method: "POST", body: { email, password } }),
  me: () => request("/api/me"),
  updateProfile: (fields) => request("/api/me/profile", { method: "PUT", body: fields }),

  cuisines: () => request("/api/cuisines"),
  dishes: (params) => request(`/api/dishes${qs(params)}`),
  restaurants: (params) => request(`/api/restaurants${qs(params)}`),
  menu: (id) => request(`/api/restaurants/${id}/menu`),

  cart: () => request("/api/cart"),
  addToCart: (dishId, qty = 1, replace = false) =>
    request("/api/cart/items", { method: "POST", body: { dish_id: dishId, qty, replace } }),
  setQty: (dishId, qty) =>
    request(`/api/cart/items/${dishId}`, { method: "PATCH", body: { qty } }),
  clearCart: () => request("/api/cart", { method: "DELETE" }),

  preview: () => request("/api/orders/preview", { method: "POST" }),
  place: (confirmationId, acknowledge = false) =>
    request("/api/orders", {
      method: "POST",
      body: { confirmation_id: confirmationId, acknowledge_warnings: acknowledge },
    }),
  orders: () => request("/api/orders"),
  cancelOrder: (id) => request(`/api/orders/${id}/cancel`, { method: "POST" }),

  genie: (message, lastDishIds = []) =>
    request("/api/genie/chat", { method: "POST", body: { message, last_dish_ids: lastDishIds } }),
  health: () => request("/health"),
};
