import { cuisineLook } from "../constants.js";
import { formatINR } from "../format.js";
import { ClockIcon, StarIcon } from "./Icons.jsx";

export default function RestaurantCard({ restaurant: r, onOpen }) {
  const look = cuisineLook(r.cuisine);
  return (
    <button type="button" className={`rest-card${r.is_open ? "" : " is-closed"}`} style={{ "--hue": look.hue }} onClick={() => onOpen(r.id)}>
      <span className="rest-plate" aria-hidden="true">{look.emoji}</span>
      <span className="rest-info">
        <span className="rest-name">{r.name}</span>
        <span className="rest-sub">{r.cuisine}</span>
        <span className="dish-meta">
          <span className="meta-item">
            <StarIcon width={13} height={13} className="star" />
            {r.rating.toFixed(1)}
          </span>
          <span className="meta-item">
            <ClockIcon width={13} height={13} />
            ~{r.eta_minutes} min
          </span>
          <span className="meta-item">{formatINR(r.delivery_fee)} delivery</span>
        </span>
      </span>
      <span className={`pill ${r.is_open ? "pill-open" : "pill-closed"}`}>{r.is_open ? "Open" : "Closed"}</span>
    </button>
  );
}
