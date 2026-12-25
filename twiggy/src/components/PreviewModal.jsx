import { useEffect, useRef, useState } from "react";
import { api } from "../api.js";
import { useCart } from "../cart/useCart.js";
import { formatINR } from "../format.js";
import { useNow, useQuery } from "../hooks.js";
import { useToast } from "../toast/useToast.js";
import { CloseIcon, ClockIcon, InfoIcon } from "./Icons.jsx";

function Body({ preview, onClose, onPlaced, onRefresh }) {
  const { refresh } = useCart();
  const toast = useToast();
  const [ack, setAck] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const now = useNow(true);

  const order = preview.order;
  const left = Math.max(0, Math.round((new Date(preview.expires_at).getTime() - now) / 1000));
  const expired = left === 0;
  const mustAck = preview.requires_acknowledgement;

  async function place() {
    setBusy(true);
    setError("");
    try {
      const placed = await api.place(preview.confirmation_id, ack);
      await refresh();
      toast.success(`Order #${placed.id} placed. Track it under Orders.`);
      onPlaced(placed);
    } catch (err) {
      setError(err.message);
      setBusy(false);
    }
  }

  return (
    <>
      <header className="modal-head">
        <div>
          <h2>Review your order</h2>
          <p className="muted">From {order.restaurant.name}</p>
        </div>
        <button type="button" className="icon-btn" onClick={onClose} aria-label="Close">
          <CloseIcon />
        </button>
      </header>

      <div className="modal-body">
        <ul className="cart-items">
          {order.items.map((i) => (
            <li key={i.dish_id} className="review-line">
              <span>{i.qty} × {i.name}</span>
              <span>{formatINR(i.line_total)}</span>
            </li>
          ))}
        </ul>
        <dl className="bill">
          <div><dt>Subtotal</dt><dd>{formatINR(order.subtotal)}</dd></div>
          <div><dt>Delivery</dt><dd>{formatINR(order.delivery_fee)}</dd></div>
          <div className="bill-total"><dt>Total</dt><dd>{formatINR(order.total)}</dd></div>
        </dl>
        <p className="review-meta">
          <ClockIcon width={16} height={16} /> About {order.eta_minutes} min to {order.address}, {order.city}
        </p>

        {order.warnings.length > 0 && (
          <div className="notice notice-warn" role="alert">
            <InfoIcon width={18} height={18} />
            <div>
              {order.warnings.map((w) => (
                <p key={w.code}>{w.message}.</p>
              ))}
              <label className="check">
                <input type="checkbox" checked={ack} onChange={(e) => setAck(e.target.checked)} />
                <span>Yes, I want to place this order</span>
              </label>
            </div>
          </div>
        )}
        {error && <div className="notice notice-error" role="alert">{error}</div>}
      </div>

      <footer className="modal-foot">
        <p className={`expiry${expired ? " is-bad" : ""}`}>
          {expired ? "Preview expired" : `Preview valid for ${Math.floor(left / 60)}:${String(left % 60).padStart(2, "0")}`}
        </p>
        <div className="btn-row">
          <button type="button" className="btn btn-ghost" onClick={onClose} disabled={busy}>
            Back to cart
          </button>
          {expired || error ? (
            <button type="button" className="btn btn-primary" onClick={onRefresh} disabled={busy}>
              Preview again
            </button>
          ) : (
            <button type="button" className="btn btn-primary" onClick={place} disabled={busy || (mustAck && !ack)}>
              {busy ? "Placing…" : `Place order · ${formatINR(order.total)}`}
            </button>
          )}
        </div>
      </footer>
    </>
  );
}

export default function PreviewModal({ open, onClose, onPlaced }) {
  const ref = useRef(null);
  const [attempt, setAttempt] = useState(0);
  const { data, error, loading } = useQuery(open ? `preview|${attempt}` : null, api.preview);

  useEffect(() => {
    const dialog = ref.current;
    if (!dialog) return;
    if (open && !dialog.open) dialog.showModal();
    if (!open && dialog.open) dialog.close();
  }, [open]);

  return (
    <dialog ref={ref} className="modal" aria-label="Review your order" onClose={onClose}>
      {open && (
        <div className="modal-inner">
          {error && !loading && (
            <>
              <header className="modal-head">
                <h2>Can&rsquo;t review this order</h2>
                <button type="button" className="icon-btn" onClick={onClose} aria-label="Close"><CloseIcon /></button>
              </header>
              <div className="modal-body">
                <div className="notice notice-error" role="alert">{error.message}</div>
              </div>
              <footer className="modal-foot">
                <span />
                <button type="button" className="btn btn-ghost" onClick={onClose}>Back to cart</button>
              </footer>
            </>
          )}
          {!error && (!data || loading) && <p className="modal-loading" role="status">Preparing your preview…</p>}
          {!error && data && !loading && (
            <Body key={data.confirmation_id} preview={data} onClose={onClose} onPlaced={onPlaced} onRefresh={() => setAttempt((a) => a + 1)} />
          )}
        </div>
      )}
    </dialog>
  );
}
