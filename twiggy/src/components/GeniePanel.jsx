import { useEffect, useRef, useState } from "react";
import { api } from "../api.js";
import { useCart } from "../cart/useCart.js";
import { allergenLabel, cuisineLook, dietInfo } from "../constants.js";
import { firstName, formatINR, listToSentence } from "../format.js";
import DishImage from "./DishImage.jsx";
import { CheckIcon, SendIcon, SparkIcon } from "./Icons.jsx";
import QtyControl from "./QtyControl.jsx";
import Spice from "./Spice.jsx";
import VegMark from "./VegMark.jsx";

const STARTERS = [
  "Something spicy under ₹300 that arrives in 30 minutes",
  "Do you have a dessert under ₹150?",
  "What's the best rated dish near me?",
];

function greeting(user) {
  const bits = [`keep to your ${dietInfo(user.diet).label.toLowerCase()} diet`];
  if (user.allergens.length) {
    bits.push(`leave out ${listToSentence(user.allergens.map((a) => allergenLabel(a).toLowerCase()))}`);
  }
  return `Hi ${firstName(user.name)}! Ask me if something is available, like "do you have a dessert under ₹150?" I'll ${listToSentence(bits)}, and I never place an order without your confirmation.`;
}

function GenieDish({ dish }) {
  return (
    <li className="gdish">
      <span className="gthumb">
        <DishImage name={dish.name} id={dish.id} emoji={cuisineLook(dish.restaurant.cuisine).emoji} size={120} />
      </span>
      <VegMark type={dish.veg_type === "nonveg" ? "nonveg" : dish.veg_type === "egg" ? "egg" : "veg"} size={14} />
      <span className="gdish-info">
        <span className="gdish-name">{dish.name}</span>
        <span className="gdish-sub">
          {dish.restaurant.name} · {dish.eta_minutes} min · <Spice level={dish.spice_level} />
        </span>
      </span>
      <span className="gdish-side">
        <span className="price">{formatINR(dish.price)}</span>
        <QtyControl dish={dish} compact />
      </span>
    </li>
  );
}

export default function GeniePanel({ user, hidden, onOpenCart }) {
  const { refresh } = useCart();
  const [messages, setMessages] = useState(() => [{ id: 0, role: "genie", text: greeting(user), suggestions: STARTERS }]);
  const [draft, setDraft] = useState("");
  const [busy, setBusy] = useState(false);
  const endRef = useRef(null);
  const inputRef = useRef(null);
  const nextId = useRef(1);

  useEffect(() => {
    if (hidden) return;
    const calm = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    endRef.current?.scrollIntoView({ behavior: calm ? "auto" : "smooth", block: "end" });
  }, [messages, busy, hidden]);

  async function send(text) {
    const clean = text.trim();
    if (!clean || busy) return;
    setMessages((m) => [...m.map((x) => ({ ...x, suggestions: [] })), { id: nextId.current++, role: "user", text: clean }]);
    setDraft("");
    if (inputRef.current) inputRef.current.style.height = "auto";
    setBusy(true);
    try {
      // Tell Genie which dishes were on screen, so "add the first one" has a meaning.
      const lastShown = [...messages].reverse().find((m) => m.dishes?.length)?.dishes ?? [];
      const out = await api.genie(clean, lastShown.map((d) => d.id));
      if (out.cart_changed) await refresh();
      setMessages((m) => [
        ...m,
        { id: nextId.current++, role: "genie", text: out.reply, dishes: out.dishes, rules: out.rules, suggestions: out.suggestions, action: out.action },
      ]);
    } catch (err) {
      setMessages((m) => [...m, { id: nextId.current++, role: "genie", text: `Sorry, something went wrong: ${err.message}`, error: true }]);
    } finally {
      setBusy(false);
    }
  }

  const onChange = (e) => {
    setDraft(e.target.value);
    const el = e.target;
    el.style.height = "auto";
    el.style.height = `${Math.min(el.scrollHeight, 120)}px`;
  };

  const onKeyDown = (e) => {
    if (e.key === "Enter" && !e.shiftKey && !e.nativeEvent.isComposing) {
      e.preventDefault();
      send(draft);
    }
  };

  return (
    <section className="genie" hidden={hidden} aria-label="Genie assistant">
      <div className="messages" role="log" aria-live="polite">
        {messages.map((m) => (
          <div key={m.id} className={`msg msg-${m.role}`}>
            {m.role === "genie" && (
              <span className="genie-avatar" aria-hidden="true">
                <SparkIcon width={16} height={16} />
              </span>
            )}
            <div className="msg-col">
              <p className={`bubble${m.error ? " bubble-error" : ""}`}>
                <span className="sr-only">{m.role === "genie" ? "Genie: " : "You: "}</span>
                {m.text}
              </p>
              {m.dishes?.length > 0 && (
                <ul className="gdishes">
                  {m.dishes.map((d) => (
                    <GenieDish key={d.id} dish={d} />
                  ))}
                </ul>
              )}
              {m.dishes?.length > 0 && m.rules?.length > 0 && (
                <p className="checked">
                  <CheckIcon width={14} height={14} />
                  <span>Checked: {m.rules.join(" · ")}</span>
                </p>
              )}
              {m.action === "open_cart" && (
                <button type="button" className="btn btn-ghost btn-sm" onClick={onOpenCart}>
                  Open cart
                </button>
              )}
              {m.suggestions?.length > 0 && (
                <div className="starters">
                  {m.suggestions.map((s) => (
                    <button key={s} type="button" className="starter" onClick={() => send(s)}>
                      {s}
                    </button>
                  ))}
                </div>
              )}
            </div>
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
          placeholder="Is paneer biryani available?"
          aria-label="Message Genie"
        />
        <button className="send" disabled={!draft.trim() || busy} aria-label="Send message">
          <SendIcon />
        </button>
      </form>
    </section>
  );
}
