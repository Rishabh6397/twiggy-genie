import { formatINR } from "../format.js";
import { CloseIcon } from "./Icons.jsx";
import VegMark from "./VegMark.jsx";

// cart = { restaurant: string | null, items: [{ id, name, qty, price, veg_type }] }
export default function CartPanel({ cart, open, onClose }) {
  const empty = cart.items.length === 0;
  const subtotal = cart.items.reduce((sum, i) => sum + i.price * i.qty, 0);

  return (
    <>
      {open && <div className="scrim" onClick={onClose} aria-hidden="true" />}
      <aside className={`cart${open ? " is-open" : ""}`} aria-label="Your cart">
        <header className="cart-head">
          <div>
            <h2>Your cart</h2>
            {cart.restaurant && <p className="muted">{cart.restaurant}</p>}
          </div>
          <button type="button" className="icon-btn cart-close" onClick={onClose} aria-label="Close cart">
            <CloseIcon />
          </button>
        </header>

        <div className="cart-body">
          {empty ? (
            <div className="cart-empty">
              <svg viewBox="0 0 120 120" width="112" height="112" aria-hidden="true">
                <circle cx="60" cy="60" r="32" className="plate-ring" />
                <circle cx="60" cy="60" r="21" className="plate-core" />
                <path d="M11 28v14M17 28v14M23 28v14M11 42c0 5 3 7 6 7s6-2 6-7M17 49v33M106 28c-6 6-8 14-8 24h8v30" className="plate-cutlery" />
              </svg>
              <p className="cart-empty-title">Nothing here yet</p>
              <p className="muted">Ask Genie for a dish and it will show up here as it&rsquo;s added.</p>
            </div>
          ) : (
            <ul className="cart-items">
              {cart.items.map((i) => (
                <li key={i.id}>
                  <VegMark type={i.veg_type} size={15} />
                  <span className="cart-item-name">
                    {i.name}
                    <small>Qty {i.qty}</small>
                  </span>
                  <span className="cart-item-price">{formatINR(i.price * i.qty)}</span>
                </li>
              ))}
            </ul>
          )}
        </div>

        <footer className="cart-foot">
          <dl className="bill">
            <div>
              <dt>Subtotal</dt>
              <dd>{empty ? "–" : formatINR(subtotal)}</dd>
            </div>
            <div>
              <dt>Delivery estimate</dt>
              <dd>–</dd>
            </div>
          </dl>
          <p className="cart-note">
            Genie shows you a full preview of this cart and waits for your yes before anything is
            ordered.
          </p>
        </footer>
      </aside>
    </>
  );
}
