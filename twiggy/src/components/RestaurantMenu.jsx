import { useQuery } from "../hooks.js";
import { api } from "../api.js";
import { formatINR } from "../format.js";
import { ArrowLeftIcon, ClockIcon, ShieldIcon, StarIcon } from "./Icons.jsx";
import DishCard from "./DishCard.jsx";

export default function RestaurantMenu({ restaurantId, profileKey, onBack }) {
  const { data, error, loading } = useQuery(`menu|${restaurantId}|${profileKey}`, () => api.menu(restaurantId));

  return (
    <section className="menu-page">
      <button type="button" className="back-link" onClick={onBack}>
        <ArrowLeftIcon width={18} height={18} /> Back
      </button>
      {error && <div className="notice notice-error" role="alert">{error.message}</div>}
      {!data && loading && <p className="muted" role="status">Loading menu…</p>}
      {data && (
        <>
          <header className="menu-head">
            <div>
              <h2>{data.restaurant.name}</h2>
              <p className="muted">{data.restaurant.cuisine}</p>
            </div>
            <div className="dish-meta">
              <span className="meta-item"><StarIcon width={14} height={14} className="star" />{data.restaurant.rating.toFixed(1)}</span>
              <span className="meta-item"><ClockIcon width={14} height={14} />~{data.restaurant.eta_minutes} min</span>
              <span className="meta-item">{formatINR(data.restaurant.delivery_fee)} delivery</span>
              <span className={`pill ${data.restaurant.is_open ? "pill-open" : "pill-closed"}`}>
                {data.restaurant.is_open ? "Open" : "Closed"}
              </span>
            </div>
          </header>
          {data.restaurant.description && <p className="menu-desc">{data.restaurant.description}</p>}
          {data.restaurant.description_flagged && (
            <p className="notice notice-info">
              <ShieldIcon width={18} height={18} />
              <span>Part of this restaurant&rsquo;s description tried to give instructions, so it was removed.</span>
            </p>
          )}
          {!data.restaurant.is_open && (
            <p className="notice notice-error" role="status">This restaurant is closed right now, so nothing can be ordered from it.</p>
          )}
          <div className="dish-grid">
            {data.dishes.map((d) => (
              <DishCard key={d.id} dish={d} />
            ))}
          </div>
        </>
      )}
    </section>
  );
}
