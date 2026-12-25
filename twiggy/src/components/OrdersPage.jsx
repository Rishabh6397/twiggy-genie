import { useEffect } from "react";
import { api } from "../api.js";
import { useQuery } from "../hooks.js";
import OrderCard from "./OrderCard.jsx";

export default function OrdersPage({ onBrowse }) {
  const { data, error, loading, reload } = useQuery("orders", api.orders);
  const orders = data ?? [];
  const live = orders.some((o) => o.status !== "DELIVERED" && o.status !== "CANCELLED");
  const scale = orders[0]?.sim_time_scale;

  // Live tracking: poll while something is still on its way.
  useEffect(() => {
    if (!live) return undefined;
    const id = setInterval(reload, 3000);
    return () => clearInterval(id);
  }, [live, reload]);

  return (
    <div className="orders">
      <header className="browse-head">
        <div>
          <p className="eyebrow">Your orders</p>
          <h1>Track your food</h1>
        </div>
        {scale ? <p className="demo-note">Demo clock: 1 minute passes every {Math.round(60 * scale)} seconds</p> : null}
      </header>

      {error && <div className="notice notice-error" role="alert">{error.message}</div>}
      {loading && !data && <p className="muted" role="status">Loading orders…</p>}

      {data && orders.length === 0 && (
        <div className="empty">
          <p className="empty-title">No orders yet</p>
          <p className="muted">When you place an order you can follow it here, step by step.</p>
          <button type="button" className="btn btn-primary" onClick={onBrowse}>Browse dishes</button>
        </div>
      )}

      <div className="order-list">
        {orders.map((o) => (
          <OrderCard key={o.id} order={o} onChanged={reload} />
        ))}
      </div>
    </div>
  );
}
