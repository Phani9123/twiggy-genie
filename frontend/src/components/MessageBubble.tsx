
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { Sparkles, UserRound, Clock3 } from "lucide-react";

import ToolTrace from "./ToolTrace";
import type { Message } from "../types";

export default function MessageBubble({
  message,
}: {
  message: Message;
}) {
  const assistant = message.role === "assistant";

  return (
    <article
      className={`message-row ${
        assistant ? "assistant-message" : "user-message"
      }`}
    >
      <div className={`avatar ${assistant ? "genie-avatar" : ""}`}>
        {assistant ? (
          <Sparkles size={19} />
        ) : (
          <UserRound size={19} />
        )}
      </div>

      <div className="message-body">
        <div className="message-author">
          {assistant ? "Twiggy Genie" : "You"}
        </div>

        <div className="message-content">
          <ReactMarkdown remarkPlugins={[remarkGfm]}>
            {message.content}
          </ReactMarkdown>
        </div>

        {message.trace && (
          <ToolTrace traces={message.trace} />
        )}

        {message.latency !== undefined && (
          <div className="message-metadata">
            <Clock3 size={12} />
            {(message.latency / 1000).toFixed(2)}s

            {message.usage && (
              <span>
                · {message.usage.total_tokens.toLocaleString()} tokens
              </span>
            )}
          </div>
        )}
      </div>
    </article>
  );
}
