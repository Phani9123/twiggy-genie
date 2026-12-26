
import { useState, useRef } from "react";
import { api } from "../services/api";

import type {
  Profile,
  Cart,
  Order,
  Message,
} from "../types";

export function useGenie() {
  const [token, setToken] = useState("");
  const [profile, setProfile] = useState<Profile | null>(null);
  const [messages, setMessages] = useState<Message[]>([]);
  const [cart, setCart] = useState<Cart | null>(null);
  const [order, setOrder] = useState<Order | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [awaitingConfirmation, setAwaitingConfirmation] =
    useState(false);
  const [awaitingHighTotal, setAwaitingHighTotal] =
    useState(false);

  const busy = useRef(false);

  async function startSession(nextProfile: Profile) {
    if (busy.current) return;

    busy.current = true;
    setLoading(true);
    setError("");

    try {
      const result = await api.createSession(nextProfile);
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
        err instanceof Error ? err.message : "Session failed",
      );
    } finally {
      busy.current = false;
      setLoading(false);
    }
  }

  async function sendMessage(text: string) {
    const message = text.trim();

    if (!message || !token || busy.current) return;

    busy.current = true;
    setLoading(true);
    setError("");

    setMessages((previous) => [
      ...previous,
      {
        id: crypto.randomUUID(),
        role: "user",
        content: message,
      },
    ]);

    try {
      const result = await api.chat(token, message);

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

      setCart(result.cart);
      setAwaitingConfirmation(result.awaiting_confirmation);
      setAwaitingHighTotal(result.awaiting_high_total);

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

      try {
        setCart(await api.getCart(token));
      } catch {
        // Preserve the last known cart if refresh fails.
      }
    } finally {
      busy.current = false;
      setLoading(false);
    }
  }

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
      setAwaitingConfirmation(false);
      setAwaitingHighTotal(false);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Cart update failed",
      );
    } finally {
      busy.current = false;
      setLoading(false);
    }
  }

  function resetSession() {
    if (busy.current) return;

    setToken("");
    setProfile(null);
    setMessages([]);
    setCart(null);
    setOrder(null);
    setError("");
    setAwaitingConfirmation(false);
    setAwaitingHighTotal(false);
  }

  return {
    token,
    profile,
    messages,
    cart,
    order,
    loading,
    error,
    awaitingConfirmation,
    awaitingHighTotal,
    startSession,
    sendMessage,
    changeQuantity,
    resetSession,
  };
}
