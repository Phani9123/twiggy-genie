
import { useState, useRef } from "react";
import { api } from "../services/api";

import type {
  Profile,
  Cart,
  Order,
  Message,
  ToolTrace,
} from "../types";

export function useGenie() {
  const [token, setToken] = useState("");

  const [profile, setProfile] =
    useState<Profile | null>(null);

  const [messages, setMessages] =
    useState<Message[]>([]);

  const [cart, setCart] =
    useState<Cart | null>(null);

  const [order, setOrder] =
    useState<Order | null>(null);

  const [loading, setLoading] = useState(false);

  const [error, setError] = useState("");

  // Real-time MCP execution state
  const [liveTraces, setLiveTraces] =
    useState<ToolTrace[]>([]);

  const [activeTool, setActiveTool] =
    useState("");

  const [awaitingConfirmation, setAwaitingConfirmation] =
    useState(false);

  const [awaitingHighTotal, setAwaitingHighTotal] =
    useState(false);

  // Prevent concurrent requests and duplicate submissions
  const busy = useRef(false);

  // ------------------------------------------
  // Start a new user session
  // ------------------------------------------

  async function startSession(
    nextProfile: Profile,
    account?: {email: string; password: string; address: string},
  ) {
    return establishSession(() => account
      ? api.signup(nextProfile, account.email, account.password, account.address)
      : api.createSession(nextProfile));
  }

  async function loginSession(email: string, password: string) {
    return establishSession(() => api.login(email, password));
  }

  async function establishSession(authenticate: () => Promise<{token: string}>) {
    if (busy.current) return;

    busy.current = true;

    setLoading(true);
    setError("");
    setLiveTraces([]);
    setActiveTool("");

    try {
      const result = await authenticate();
      const nextProfile = await api.getProfile(result.token);

      const initialCart = await api.getCart(result.token);

      setToken(result.token);
      setProfile(nextProfile);
      setCart(initialCart);
      setOrder(null);

      setAwaitingConfirmation(false);
      setAwaitingHighTotal(false);

      setMessages([
        {
          id: crypto.randomUUID(),
          role: "assistant",
          content:
            `Hello! I'm **Twiggy Genie**, your AI food assistant.\n\n` +
            `I'll help you find food in **${nextProfile.city}** ` +
            `within your **₹${nextProfile.budget} budget**, ` +
            `while respecting your dietary preferences.\n\n` +
            `What are you craving today?`,
        },
      ]);

    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Session failed",
      );

    } finally {
      busy.current = false;
      setLoading(false);
    }
  }

  // ------------------------------------------
  // Send message using real-time streaming
  // ------------------------------------------

  async function sendMessage(text: string) {
    const message = text.trim();

    if (!message || !token || busy.current) return;

    busy.current = true;

    setLoading(true);
    setError("");

    // Clear previous execution state
    setLiveTraces([]);
    setActiveTool("");

    // Disable confirmation controls while processing
    setAwaitingConfirmation(false);
    setAwaitingHighTotal(false);

    // Display user message immediately
    setMessages((previous) => [
      ...previous,
      {
        id: crypto.randomUUID(),
        role: "user",
        content: message,
      },
    ]);

    try {
      const result = await api.streamChat(
        token,
        message,
        (event) => {

          // MCP tool execution started
          if (event.type === "tool_start") {
            setActiveTool(event.tool);
          }

          // MCP tool execution completed
          if (event.type === "tool_result") {
            setLiveTraces((previous) => [
              ...previous,
              event.trace,
            ]);

            setActiveTool("");

            const toolResult = event.trace.result;

            // Update cart immediately after successful
            // cart-related MCP operations
            if (
              event.trace.success &&
              (
                event.trace.tool === "add_to_cart" ||
                event.trace.tool === "view_cart"
              ) &&
              toolResult &&
              typeof toolResult === "object" &&
              "items" in toolResult &&
              "total" in toolResult &&
              Array.isArray(toolResult.items) &&
              typeof toolResult.total === "number"
            ) {
              setCart(toolResult as unknown as Cart);
            }
          }
        },
      );

      // Display completed assistant response
      setMessages((previous) => [
        ...previous,
        {
          id: crypto.randomUUID(),
          role: "assistant",
          content: result.reply,
          trace: result.tool_trace,
          latency: result.latency_ms,
          usage: result.usage,
        },
      ]);

      // Synchronize final cart state
      setCart(result.cart);

      // Synchronize confirmation state
      setAwaitingConfirmation(
        result.awaiting_confirmation,
      );

      setAwaitingHighTotal(
        result.awaiting_high_total,
      );

      // Update order tracking when an order is placed
      if (result.order) {
        setOrder(result.order);
      }

    } catch (err) {
      setAwaitingConfirmation(false);
      setAwaitingHighTotal(false);

      setError(
        err instanceof Error
          ? err.message
          : "Unable to contact Genie",
      );

      // Recover actual cart state after a failed request
      try {
        const latestCart = await api.getCart(token);

        setCart(latestCart);

      } catch {
        // Preserve the last known cart if refresh fails
      }

    } finally {
      busy.current = false;

      setLoading(false);
      setActiveTool("");
      setLiveTraces([]);
    }
  }

  // ------------------------------------------
  // Update or remove cart item quantity
  // ------------------------------------------

  async function changeQuantity(
    dishId: string,
    quantity: number,
  ) {
    if (!token || busy.current) return;

    busy.current = true;

    setLoading(true);
    setError("");

    try {
      const updated = await api.updateCart(
        token,
        dishId,
        quantity,
        quantity === 0 ? "remove" : "set",
      );

      setCart(updated);

      // Cart changes invalidate the previous preview
      setAwaitingConfirmation(false);
      setAwaitingHighTotal(false);

    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Cart update failed",
      );

    } finally {
      busy.current = false;
      setLoading(false);
    }
  }

  // ------------------------------------------
  // Reset the current user session
  // ------------------------------------------

  function resetSession() {
    if (busy.current) return;

    if (token) void api.logout(token).catch(() => undefined);
    setToken("");
    setProfile(null);
    setMessages([]);
    setCart(null);
    setOrder(null);
    setError("");

    setLoading(false);
    setLiveTraces([]);
    setActiveTool("");

    setAwaitingConfirmation(false);
    setAwaitingHighTotal(false);
  }

  // ------------------------------------------
  // Expose state and functions to components
  // ------------------------------------------

  return {
    token,
    profile,
    messages,
    cart,
    order,
    loading,
    error,

    // Streaming state
    liveTraces,
    activeTool,

    // Confirmation state
    awaitingConfirmation,
    awaitingHighTotal,

    // Session and commerce actions
    startSession,
    loginSession,
    sendMessage,
    changeQuantity,
    resetSession,
  };
}
