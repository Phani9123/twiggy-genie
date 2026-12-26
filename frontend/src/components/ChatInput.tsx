
import { useState } from "react";
import { ArrowUp, LoaderCircle } from "lucide-react";

interface Props {
  onSend: (message: string) => Promise<void>;
  loading: boolean;
}

export default function ChatInput({
  onSend,
  loading,
}: Props) {
  const [value, setValue] = useState("");

  function submit() {
    const text = value.trim();

    if (!text || loading) return;

    setValue("");
    void onSend(text);
  }

  return (
    <div className="composer-area">
      <form
        className="composer"
        onSubmit={(event) => {
          event.preventDefault();
          submit();
        }}
      >
        <textarea
          value={value}
          maxLength={4000}
          rows={2}
          placeholder="What are you craving today?"
          onChange={(event) => setValue(event.target.value)}
          onKeyDown={(event) => {
            if (
              event.key === "Enter" &&
              !event.shiftKey &&
              !event.nativeEvent.isComposing
            ) {
              event.preventDefault();
              submit();
            }
          }}
        />

        <button
          type="submit"
          className="send-button"
          aria-label="Send message"
          disabled={loading || !value.trim()}
        >
          {loading ? (
            <LoaderCircle className="spin" size={20} />
          ) : (
            <ArrowUp size={20} />
          )}
        </button>
      </form>

      <p className="composer-note">
        AI-assisted ordering · Simulated payments and delivery
      </p>
    </div>
  );
}
