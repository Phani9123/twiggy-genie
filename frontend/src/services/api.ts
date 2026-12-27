
import type {
  Profile,
  Cart,
  ChatResponse,
  Order,
  StreamEvent,
} from "../types";

const API_URL = (
  import.meta.env.VITE_API_BASE_URL ||
  (import.meta.env.PROD ? "" : "http://127.0.0.1:8002")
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

  signup(profile: Profile, email: string, password: string, address: string) {
    return request<{ token: string }>("/api/auth/signup", {
      method: "POST", body: JSON.stringify({profile, email, password, address}),
    });
  },

  login(email: string, password: string) {
    return request<{ token: string }>("/api/auth/login", {
      method: "POST", body: JSON.stringify({email, password}),
    });
  },

  getProfile(token: string) {
    return request<Profile>("/api/profile", {}, token);
  },

  logout(token: string) {
    return request<{success: boolean}>("/api/auth/logout", {method: "POST"}, token);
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

  
  async streamChat(
    token: string,
    message: string,
    onEvent: (event: StreamEvent) => void,
  ): Promise<ChatResponse> {
    const response = await fetch(
      `${API_URL}/api/chat/stream`,
      {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({ message }),
        signal: AbortSignal.timeout(180000),
      },
    );

    if (!response.ok) {
      const data = await response.json().catch(() => null);

      throw new Error(
        typeof data?.detail === "string"
          ? data.detail
          : `Streaming request failed (${response.status})`,
      );
    }

    if (!response.body) {
      throw new Error("Streaming is unavailable");
    }

    const reader = response.body.getReader();
    const decoder = new TextDecoder();

    let buffer = "";
    let finalResult: ChatResponse | null = null;

    function processLine(line: string) {
      if (!line.trim()) return;

      const event = JSON.parse(line) as StreamEvent;

      if (event.type === "error") {
        throw new Error(event.message);
      }

      if (event.type === "final") {
        finalResult = event.data;
      }

      onEvent(event);
    }

    try {
      while (true) {
        const { value, done } = await reader.read();

        if (done) {
          buffer += decoder.decode();
          break;
        }

        buffer += decoder.decode(value, {
          stream: true,
        });

        const lines = buffer.split("\n");

        buffer = lines.pop() ?? "";

        for (const line of lines) {
          processLine(line);
        }
      }

      if (buffer.trim()) {
        processLine(buffer);
      }

      if (!finalResult) {
        throw new Error(
          "Stream ended before the final response. Check your cart before retrying.",
        );
      }

      return finalResult;

    } finally {
      await reader.cancel().catch(() => undefined);
      reader.releaseLock();
    }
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
