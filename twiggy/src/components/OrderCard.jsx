import { useState } from "react";
import { api } from "../api.js";
import { formatINR } from "../format.js";
import { useToast } from "../toast/useToast.js";

const STEPS = [
  ["PLACED", "Placed"],
  ["ACCEPTED", "Accepted"],
  ["PREPARING", "Preparing"],
  ["OUT_FOR_DELIVERY", "On the way"],
  ["DELIVERED", "Delivered"],
];

const LABEL = Object.fromEntries(STEPS);
LABEL.CANCELLED = "Cancelled";

export default function OrderCard({ order, onChanged }) {
  const toast = useToast();
  const [confirming, setConfirming] = useState(false);
  const [busy, setBusy] = useState(false);
  const cancelled = order.status === "CANCELLED";
  const reached = STEPS.findIndex(([s]) => s === order.status);

  async function cancel() {
    setBusy(true);
    try {
      await api.cancelOrder(order.id);
      toast.success(`Order #${order.id} cancelled.`);
      onChanged();
    } catch (err) {
      toast.error(err.message);
      onChanged();
    } finally {
      setBusy(false);
      setConfirming(false);
    }
  }

  return (
    <article className={`order${cancelled ? " is-cancelled" : ""}`}>
      <header className="order-head">
        <div>
          <h3>{order.restaurant.name}</h3>
          <p className="muted">Order #{order.id}</p>
        </div>
        <span className={`status status-${order.status.toLowerCase()}`}>{LABEL[order.status]}</span>
      </header>

      {cancelled ? (
        <p className="order-cancelled">This order was cancelled.</p>
      ) : (
        <>
          <ol className="track" style={{ "--p": cancelled ? 0 : reached / (STEPS.length - 1) }} aria-label="Order progress">
            {STEPS.map(([s, label], i) => (
              <li key={s} className={i < reached ? "is-done" : i === reached ? "is-now" : ""} aria-current={i === reached ? "step" : undefined}>
                <span className="dot" />
                <span className="step-label">{label}</span>
              </li>
            ))}
          </ol>
          <p className="order-eta" role="status">
            {order.status === "DELIVERED"
              ? "Delivered. Enjoy your meal."
              : `Arriving in about ${order.remaining_minutes} min`}
          </p>
        </>
      )}

      <ul className="order-items">
        {order.items.map((i) => (
          <li key={i.dish_id}>
            <span>{i.qty} × {i.name}</span>
            <span>{formatINR(i.price * i.qty)}</span>
          </li>
        ))}
      </ul>
      <div className="order-foot">
        <p>
          <strong>{formatINR(order.total)}</strong>
          <span className="muted"> incl. {formatINR(order.delivery_fee)} delivery</span>
        </p>
        {order.can_cancel &&
          (confirming ? (
            <div className="btn-row">
              <button type="button" className="btn btn-ghost btn-sm" onClick={() => setConfirming(false)} disabled={busy}>Keep order</button>
              <button type="button" className="btn btn-danger btn-sm" onClick={cancel} disabled={busy}>Yes, cancel</button>
            </div>
          ) : (
            <button type="button" className="btn btn-ghost btn-sm" onClick={() => setConfirming(true)}>Cancel order</button>
          ))}
      </div>
    </article>
  );
}
