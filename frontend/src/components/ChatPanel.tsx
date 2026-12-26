
import { useEffect, useRef } from "react";
import {
  Sparkles,
  LoaderCircle,
  CheckCircle2,
  XCircle,
} from "lucide-react";

import MessageBubble from "./MessageBubble";
import ChatInput from "./ChatInput";

import type { Message, ToolTrace } from "../types";

interface Props {
  messages: Message[];
  loading: boolean;
  error: string;
  liveTraces: ToolTrace[];
  activeTool: string;
  onSend: (message: string) => Promise<void>;
}

const suggestions = [
  "Find spicy food under ₹300 within 30 minutes",
  "Recommend a light lunch for me",
  "Find the highest-rated affordable meal",
  "Suggest something for dinner within my budget",
];

const toolLabels: Record<string, string> = {
  search_restaurants: "Searching restaurants",
  get_menu: "Inspecting restaurant menu",
  add_to_cart: "Updating your cart",
  view_cart: "Checking your cart",
  preview_order: "Validating order preview",
  place_order: "Placing confirmed order",
  track_order: "Tracking your order",
  cancel_order: "Cancelling your order",
};

export default function ChatPanel({
  messages,
  loading,
  error,
  liveTraces,
  activeTool,
  onSend,
}: Props) {
  const bottom = useRef<HTMLDivElement>(null);

  useEffect(() => {
    bottom.current?.scrollIntoView({
      behavior: "smooth",
      block: "nearest",
    });
  }, [
    messages,
    loading,
    error,
    liveTraces,
    activeTool,
  ]);

  return (
    <section className="chat-panel">
      <div className="panel-heading">
        <Sparkles size={19} />

        <div>
          <h2>Genie assistant</h2>
          <p>
            Discover, customize and order through conversation
          </p>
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
          <div className="live-execution">
            <div className="live-execution-heading">
              <LoaderCircle
                size={18}
                className="spin"
              />
              Genie is working
            </div>

            {liveTraces.map((trace, index) => (
              <div
                className="live-tool-row"
                key={index}
              >
                {trace.success ? (
                  <CheckCircle2
                    size={17}
                    className="success-text"
                  />
                ) : (
                  <XCircle
                    size={17}
                    className="danger-text"
                  />
                )}

                <span>
                  {toolLabels[trace.tool] || trace.tool}
                </span>

                <small>
                  {trace.duration_ms} ms
                </small>
              </div>
            ))}

            {activeTool ? (
              <div className="live-tool-row">
                <LoaderCircle
                  size={17}
                  className="spin success-text"
                />

                <span>
                  {toolLabels[activeTool] || activeTool}
                  ...
                </span>
              </div>
            ) : (
              <div className="live-tool-row muted">
                Processing request...
              </div>
            )}

            <p className="live-execution-note">
              Live execution events from the MCP server
            </p>
          </div>
        )}

        {error && (
          <div className="error-box">{error}</div>
        )}

        <div ref={bottom} />
      </div>

      <ChatInput
        onSend={onSend}
        loading={loading}
      />
    </section>
  );
}
