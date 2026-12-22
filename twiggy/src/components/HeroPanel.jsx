import { CheckIcon } from "./Icons.jsx";
import Logo from "./Logo.jsx";

const CHECKS = [
  ["Spicy", "Dishes at spice level 4 or higher"],
  ["Under ₹300", "Cart total checked in code"],
  ["30 minutes", "Cooking time plus travel to you"],
  ["No peanuts", "Checked on every dish, every time"],
  ["Vegetarian", "Menu filtered before you see it"],
];

export default function HeroPanel() {
  return (
    <aside className="hero">
      <Logo size={40} light />

      <div className="hero-copy">
        <h1>Say what you want. Genie checks the rest.</h1>
        <p>
          Order from 120 restaurants across six cities by chatting. Your diet and allergens are
          enforced by the server, not just by the AI.
        </p>
      </div>

      <figure className="receipt" aria-label="Example of an order request being checked">
        <figcaption className="receipt-head">You said</figcaption>
        <blockquote className="receipt-quote">
          Order something spicy under ₹300 that arrives in 30 minutes, no peanuts, I&rsquo;m
          vegetarian.
        </blockquote>
        <ul className="receipt-list">
          {CHECKS.map(([title, note]) => (
            <li key={title}>
              <span className="receipt-tick">
                <CheckIcon width={14} height={14} />
              </span>
              <span>
                <strong>{title}</strong>
                <small>{note}</small>
              </span>
            </li>
          ))}
        </ul>
      </figure>
    </aside>
  );
}
