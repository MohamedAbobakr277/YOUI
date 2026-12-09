import { Fragment, useEffect, useRef } from "react";
import { ArrowUpRight, Sparkles } from "lucide-react";

function formatInlineMarkdown(text) {
  const tokens = text.split(/(\*\*[^*]+\*\*|\*[^*]+\*|`[^`]+`)/g);
  return tokens.map((token, idx) => {
    if (token.startsWith("**") && token.endsWith("**") && token.length > 4) {
      return <strong key={idx}>{token.slice(2, -2)}</strong>;
    }
    if (token.startsWith("*") && token.endsWith("*") && token.length > 2) {
      return <em key={idx}>{token.slice(1, -1)}</em>;
    }
    if (token.startsWith("`") && token.endsWith("`") && token.length > 2) {
      return (
        <code key={idx} className="chat-inline-code">
          {token.slice(1, -1)}
        </code>
      );
    }
    return <Fragment key={idx}>{token}</Fragment>;
  });
}

export function MessageList({
  messages,
  streamingContent,
  isStreaming,
  statusLabel,
  suggestions,
  onPickSuggestion,
  specSlot,
}) {
  const endRef = useRef(null);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, streamingContent, isStreaming, specSlot]);

  const showEmpty = messages.length === 0 && !isStreaming;

  return (
    <div className="chat-messages-scroll">
      {showEmpty ? (
        <div className="chat-empty-state">
          <span className="eyebrow">YouI Discovery Studio</span>
          <h3>
            Tell me about your <em>brand</em>.
          </h3>
          <p>
            Describe what you are building and I will guide you through five quick questions —
            identity, audience, palette &amp; fonts, screens, and CTA — to craft a unique UI
            Design Specification.
          </p>
          <div className="suggestion-list chat-starter-chips">
            {[
              "A specialty coffee shop called RoastCraft",
              "A calm telehealth clinic for busy professionals",
              "A sleek B2B SaaS workspace for engineering teams",
            ].map((starter, idx) => (
              <button
                key={starter}
                type="button"
                className="suggestion-chip"
                onClick={() => onPickSuggestion(starter)}
              >
                <span>0{idx + 1}</span>
                <span>{starter}</span>
                <ArrowUpRight size={11} />
              </button>
            ))}
          </div>
        </div>
      ) : (
        <div className="chat-messages-stack">
          {messages.map((msg) => (
            <div
              key={msg.id}
              className={`chat-bubble-row ${msg.role === "user" ? "is-user" : "is-assistant"}`}
            >
              <div className="chat-bubble-meta">
                <span className="eyebrow">{msg.role === "user" ? "You" : "YouI Architect"}</span>
              </div>
              <div className="chat-bubble">{formatInlineMarkdown(msg.content)}</div>
            </div>
          ))}

          {isStreaming && (
            <div className="chat-bubble-row is-assistant">
              <div className="chat-bubble-meta">
                <span className="eyebrow">
                  <Sparkles size={10} /> {statusLabel || "Thinking..."}
                </span>
              </div>
              <div className="chat-bubble is-streaming">
                {streamingContent ? (
                  <>
                    {formatInlineMarkdown(streamingContent)}
                    <span className="chat-cursor-caret" aria-hidden="true" />
                  </>
                ) : (
                  <span className="chat-typing-dots" aria-label="YouI is typing">
                    <i />
                    <i />
                    <i />
                  </span>
                )}
              </div>
            </div>
          )}

          {!isStreaming && suggestions.length > 0 && (
            <div className="chat-suggestions-box">
              <span className="eyebrow">Quick replies</span>
              <div className="suggestion-list">
                {suggestions.map((chip, idx) => (
                  <button
                    key={chip}
                    type="button"
                    className="suggestion-chip"
                    onClick={() => onPickSuggestion(chip)}
                  >
                    <span>0{idx + 1}</span>
                    <span>{chip}</span>
                  </button>
                ))}
              </div>
            </div>
          )}
          {specSlot}
        </div>
      )}
      <div ref={endRef} />
    </div>
  );
}
