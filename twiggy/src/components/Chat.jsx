import { useEffect, useRef, useState } from "react";
import { allergenLabel, dietInfo, starterPrompts } from "../constants.js";
import { firstName, formatINR, listToSentence } from "../format.js";
import { askGenie } from "../genie.js";
import { InfoIcon, SendIcon, SparkIcon } from "./Icons.jsx";

function greeting(user) {
  const bits = [`keep to your ${dietInfo(user.diet).label.toLowerCase()} diet`];
  if (user.allergens.length) {
    bits.push(`leave out ${listToSentence(user.allergens.map((a) => allergenLabel(a).toLowerCase()))}`);
  }
  bits.push(`stay within ${formatINR(user.budget)} unless you say otherwise`);
  return `Hi ${firstName(user.name)}. Tell me what you feel like eating. I'll ${listToSentence(bits)}.`;
}

export default function Chat({ user }) {
  const [messages, setMessages] = useState(() => [{ id: 0, role: "genie", text: greeting(user) }]);
  const [draft, setDraft] = useState("");
  const [busy, setBusy] = useState(false);
  const endRef = useRef(null);
  const inputRef = useRef(null);
  const nextId = useRef(1);

  useEffect(() => {
    const calm = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    endRef.current?.scrollIntoView({ behavior: calm ? "auto" : "smooth", block: "end" });
  }, [messages, busy]);

  async function send(text) {
    const clean = text.trim();
    if (!clean || busy) return;
    setMessages((m) => [...m, { id: nextId.current++, role: "user", text: clean }]);
    setDraft("");
    if (inputRef.current) inputRef.current.style.height = "auto";
    setBusy(true);
    try {
      const reply = await askGenie(clean, user);
      setMessages((m) => [...m, { id: nextId.current++, role: "genie", text: reply }]);
    } finally {
      setBusy(false);
    }
  }

  const onChange = (e) => {
    setDraft(e.target.value);
    const el = e.target;
    el.style.height = "auto";
    el.style.height = `${Math.min(el.scrollHeight, 140)}px`;
  };

  const onKeyDown = (e) => {
    if (e.key === "Enter" && !e.shiftKey && !e.nativeEvent.isComposing) {
      e.preventDefault();
      send(draft);
    }
  };

  const showStarters = messages.length === 1;

  return (
    <div className="chat">
      <div className="notice notice-info chat-notice" role="status">
        <InfoIcon width={18} height={18} />
        <span>
          <strong>Preview.</strong> Genie isn&rsquo;t connected to Twiggy&rsquo;s menu and cart tools
          yet, so it can&rsquo;t search or order.
        </span>
      </div>

      <div className="messages" role="log" aria-live="polite" aria-label="Conversation with Genie">
        {messages.map((m) => (
          <div key={m.id} className={`msg msg-${m.role}`}>
            {m.role === "genie" && (
              <span className="genie-avatar" aria-hidden="true">
                <SparkIcon width={16} height={16} />
              </span>
            )}
            <p className="bubble">
              <span className="sr-only">{m.role === "genie" ? "Genie: " : "You: "}</span>
              {m.text}
            </p>
          </div>
        ))}

        {busy && (
          <div className="msg msg-genie">
            <span className="genie-avatar" aria-hidden="true">
              <SparkIcon width={16} height={16} />
            </span>
            <p className="bubble typing" role="status" aria-label="Genie is typing">
              <i />
              <i />
              <i />
            </p>
          </div>
        )}

        {showStarters && (
          <div className="starters">
            {starterPrompts(user.diet).map((p) => (
              <button key={p} type="button" className="starter" onClick={() => send(p)}>
                {p}
              </button>
            ))}
          </div>
        )}
        <div ref={endRef} />
      </div>

      <form
        className="composer"
        onSubmit={(e) => {
          e.preventDefault();
          send(draft);
        }}
      >
        <textarea
          ref={inputRef}
          rows={1}
          value={draft}
          onChange={onChange}
          onKeyDown={onKeyDown}
          placeholder="Say what you'd like to eat…"
          aria-label="Message Genie"
        />
        <button className="send" disabled={!draft.trim() || busy} aria-label="Send message">
          <SendIcon />
        </button>
      </form>
    </div>
  );
}
