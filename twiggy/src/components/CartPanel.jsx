import { useCart } from "../cart/useCart.js";
import { formatINR } from "../format.js";
import { ClockIcon, InfoIcon, PinIcon } from "./Icons.jsx";
import QtyControl from "./QtyControl.jsx";
import VegMark from "./VegMark.jsx";

export default function CartPanel({ user, hidden, onReview, onEditAddress }) {
  const { cart, clear } = useCart();
  const empty = cart.items.length === 0;
  const overBudget = cart.warnings.find((w) => w.code === "over_budget");
  const blockedItem = cart.items.find((i) => i.violations.length);
  const cantOrder = empty || cart.blocked || cart.closed || !user.address.trim();

  return (
    <section className="cart" hidden={hidden} aria-label="Your cart">
      <div className="cart-scroll">
        <div className="deliver">
          <p className="deliver-label">Delivery to</p>
          <p className="deliver-addr">
            <PinIcon width={16} height={16} />
            <span>{[user.address, user.city].filter(Boolean).join(", ") || "No address yet"}</span>
          </p>
          {!user.address.trim() && (
            <button type="button" className="link-btn" onClick={onEditAddress}>
              Add your address
            </button>
          )}
          {!empty && cart.eta_minutes != null && (
            <p className="deliver-eta">
              <ClockIcon width={15} height={15} /> About {cart.eta_minutes} min
            </p>
          )}
        </div>

        {empty ? (
          <div className="cart-empty">
            <svg viewBox="0 0 120 120" width="104" height="104" aria-hidden="true">
              <circle cx="60" cy="60" r="32" className="plate-ring" />
              <circle cx="60" cy="60" r="21" className="plate-core" />
              <path d="M11 28v14M17 28v14M23 28v14M11 42c0 5 3 7 6 7s6-2 6-7M17 49v33M106 28c-6 6-8 14-8 24h8v30" className="plate-cutlery" />
            </svg>
            <p className="cart-empty-title">Your cart is empty</p>
            <p className="muted">Add a dish from the menu, or ask Genie what&rsquo;s available.</p>
          </div>
        ) : (
          <>
            <p className="cart-from">
              From <strong>{cart.restaurant.name}</strong>
            </p>
            <ul className="cart-items">
              {cart.items.map((i) => (
                <li key={i.dish_id}>
                  <VegMark type={i.veg_type === "nonveg" ? "nonveg" : i.veg_type === "egg" ? "egg" : "veg"} size={14} />
                  <span className="cart-item-name">
                    {i.name}
                    <small>{formatINR(i.price)} each</small>
                    {i.violations.length > 0 && <small className="bad">{i.violations[0].message}: remove this</small>}
                  </span>
                  <span className="cart-item-side">
                    <QtyControl dish={{ id: i.dish_id, name: i.name }} compact />
                    <span className="cart-line">{formatINR(i.line_total)}</span>
                  </span>
                </li>
              ))}
            </ul>

            <div className="ticket">
              <dl className="bill">
                <div><dt>Subtotal</dt><dd>{formatINR(cart.subtotal)}</dd></div>
                <div><dt>Delivery</dt><dd>{formatINR(cart.delivery_fee)}</dd></div>
                <div className="bill-total"><dt>Total</dt><dd>{formatINR(cart.total)}</dd></div>
              </dl>
              {overBudget && (
                <p className="warn">
                  <InfoIcon width={16} height={16} /> {formatINR(cart.total - user.budget)} over your {formatINR(user.budget)} budget
                </p>
              )}
              {cart.closed && <p className="warn"><InfoIcon width={16} height={16} /> {cart.restaurant.name} is closed right now.</p>}
              {blockedItem && <p className="warn"><InfoIcon width={16} height={16} /> {blockedItem.name} no longer fits your profile.</p>}
            </div>
          </>
        )}
      </div>

      <footer className="cart-foot">
        <button type="button" className="btn btn-primary btn-block btn-lg" disabled={cantOrder} onClick={onReview}>
          Review order
        </button>
        <p className="cart-note">
          You&rsquo;ll see a full preview first. Nothing is ordered until you confirm it.
        </p>
        {!empty && (
          <button type="button" className="link-btn muted-link" onClick={clear}>
            Clear cart
          </button>
        )}
      </footer>
    </section>
  );
}
