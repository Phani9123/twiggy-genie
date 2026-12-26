
import type {
  Profile,
  Cart,
  ChatResponse,
  Order,
} from "../types";

const API_URL = (
  import.meta.env.VITE_API_BASE_URL ||
  "http://127.0.0.1:8002"
).replace(/\/$/, "");

async function request<T>(
  path: string,
  options: RequestInit = {},
  token?: string,
): Promise<T> {
  const headers = new Headers(options.headers);

  headers.set("Content-Type", "application/json");

  if (token) {
    headers.set("Authorization", `Bearer ${token}`);
  }

  const response = await fetch(`${API_URL}${path}`, {
    ...options,
    headers,
    signal: options.signal ?? AbortSignal.timeout(180000),
  });

  const data = await response.json().catch(() => null);

  if (!response.ok) {
    const detail = data?.detail;

    throw new Error(
      typeof detail === "string"
        ? detail
        : `Request failed (${response.status})`,
    );
  }

  return data as T;
}

export const api = {
  createSession(profile: Profile) {
    return request<{ token: string }>("/api/eval/token", {
      method: "POST",
      body: JSON.stringify(profile),
    });
  },

  chat(token: string, message: string) {
    return request<ChatResponse>(
      "/api/chat",
      {
        method: "POST",
        body: JSON.stringify({ message }),
      },
      token,
    );
  },

  getCart(token: string) {
    return request<Cart>("/api/cart", {}, token);
  },

  updateCart(
    token: string,
    dishId: string,
    quantity: number,
    operation: "add" | "set" | "remove" = "set",
  ) {
    return request<Cart>(
      "/api/cart/add",
      {
        method: "POST",
        body: JSON.stringify({
          dish_id: dishId,
          quantity,
          operation,
        }),
      },
      token,
    );
  },

  trackOrder(token: string, orderId: string) {
    return request<Order>(
      `/api/orders/${encodeURIComponent(orderId)}`,
      {},
      token,
    );
  },

  health() {
    return request<{
      status: string;
      database: string;
    }>("/health");
  },
};
