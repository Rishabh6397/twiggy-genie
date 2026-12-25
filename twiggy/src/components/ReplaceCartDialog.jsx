import { useEffect, useRef } from "react";
import { useCart } from "../cart/useCart.js";

export default function ReplaceCartDialog() {
  const { conflict, dismissConflict, add } = useCart();
  const ref = useRef(null);
  const open = Boolean(conflict);

  useEffect(() => {
    const dialog = ref.current;
    if (!dialog) return;
    if (open && !dialog.open) dialog.showModal();
    if (!open && dialog.open) dialog.close();
  }, [open]);

  return (
    <dialog ref={ref} className="modal modal-sm" aria-label="Start a new cart?" onClose={dismissConflict}>
      {conflict && (
        <div className="modal-inner">
          <header className="modal-head">
            <h2>Start a new cart?</h2>
          </header>
          <div className="modal-body">
            <p>{conflict.message}</p>
            <p className="muted">An order can only come from one restaurant.</p>
          </div>
          <footer className="modal-foot">
            <span />
            <div className="btn-row">
              <button type="button" className="btn btn-ghost" onClick={dismissConflict}>Keep my cart</button>
              <button type="button" className="btn btn-primary" onClick={() => add(conflict.dish, { replace: true })}>
                Start new cart
              </button>
            </div>
          </footer>
        </div>
      )}
    </dialog>
  );
}
