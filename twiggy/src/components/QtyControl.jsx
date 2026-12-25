import { useCart } from "../cart/useCart.js";
import { MinusIcon, PlusIcon } from "./Icons.jsx";

// "Add" button that turns into a - 2 + stepper once the dish is in the cart.
export default function QtyControl({ dish, compact = false }) {
  const { cart, busyId, add, setQty } = useCart();
  const line = cart.items.find((i) => i.dish_id === dish.id);
  const busy = busyId === dish.id;

  if (!line) {
    return (
      <button type="button" className={`btn-add${compact ? " is-compact" : ""}`} disabled={busy} onClick={() => add(dish)}>
        <PlusIcon width={16} height={16} />
        Add
      </button>
    );
  }
  return (
    <div className="stepper" role="group" aria-label={`${dish.name} quantity`}>
      <button type="button" disabled={busy} onClick={() => setQty(dish.id, line.qty - 1)} aria-label={`Remove one ${dish.name}`}>
        <MinusIcon width={16} height={16} />
      </button>
      <span aria-live="polite">{line.qty}</span>
      <button type="button" disabled={busy} onClick={() => setQty(dish.id, line.qty + 1)} aria-label={`Add one more ${dish.name}`}>
        <PlusIcon width={16} height={16} />
      </button>
    </div>
  );
}
