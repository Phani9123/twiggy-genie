
import { useEffect, useRef } from "react";
import { Sparkles, LoaderCircle } from "lucide-react";

import MessageBubble from "./MessageBubble";
import ChatInput from "./ChatInput";
import type { Message } from "../types";

interface Props {
  messages: Message[];
  loading: boolean;
  error: string;
  onSend: (message: string) => Promise<void>;
}

const suggestions = [
  "Find spicy food under ₹300 within 30 minutes",
  "Recommend a light lunch for me",
  "Find the highest-rated affordable meal",
  "Suggest something for dinner within my budget",
];

export default function ChatPanel({
  messages,
  loading,
  error,
  onSend,
}: Props) {
  const bottom = useRef<HTMLDivElement>(null);

  useEffect(() => {
    bottom.current?.scrollIntoView({
      behavior: "smooth",
    });
  }, [messages, loading, error]);

  return (
    <section className="chat-panel">
      <div className="panel-heading">
        <Sparkles size={19} />
        <div>
          <h2>Genie assistant</h2>
          <p>Discover, customize and order through conversation</p>
        </div>
      </div>

      <div className="chat-messages">
        {messages.map((message) => (
          <MessageBubble
            key={message.id}
            message={message}
          />
        ))}

        {messages.length === 1 && !loading && (
          <div className="suggestion-grid">
            {suggestions.map((suggestion) => (
              <button
                key={suggestion}
                className="suggestion"
                onClick={() => void onSend(suggestion)}
              >
                <Sparkles size={15} />
                {suggestion}
              </button>
            ))}
          </div>
        )}

        {loading && (
          <div className="thinking">
            <LoaderCircle size={19} className="spin" />
            Genie is processing your request...
          </div>
        )}

        {error && <div className="error-box">{error}</div>}

        <div ref={bottom} />
      </div>

      <ChatInput onSend={onSend} loading={loading} />
    </section>
  );
}
