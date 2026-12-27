import { cuisineLook } from "../constants.js";
import { formatINR } from "../format.js";
import DishImage from "./DishImage.jsx";
import { ClockIcon, StarIcon } from "./Icons.jsx";
import QtyControl from "./QtyControl.jsx";
import Spice from "./Spice.jsx";
import VegMark from "./VegMark.jsx";

export default function DishCard({ dish, onOpenRestaurant }) {
  const look = cuisineLook(dish.restaurant.cuisine);
  const blockedReason = !dish.safe ? dish.violations[0].message : null;
  const closed = !dish.restaurant.is_open;

  return (
    <article className={`dish${blockedReason || closed ? " is-blocked" : ""}`} style={{ "--hue": look.hue }}>
      <div className="plate">
        <DishImage name={dish.name} id={dish.id} emoji={look.emoji} />
      </div>
      <div className="dish-body">
        <div className="dish-title">
          <VegMark type={dish.veg_type === "nonveg" ? "nonveg" : dish.veg_type === "egg" ? "egg" : "veg"} size={14} />
          <h3>{dish.name}</h3>
        </div>
        {onOpenRestaurant ? (
          <button type="button" className="dish-rest" onClick={() => onOpenRestaurant(dish.restaurant.id)}>
            {dish.restaurant.name}
          </button>
        ) : (
          <span className="dish-rest-plain">{dish.restaurant.name}</span>
        )}
        <div className="dish-meta">
          <span className="meta-item">
            <StarIcon width={13} height={13} className="star" />
            {dish.rating.toFixed(1)}
          </span>
          <span className="meta-item">
            <ClockIcon width={13} height={13} />
            {dish.eta_minutes} min
          </span>
          <Spice level={dish.spice_level} />
        </div>
      </div>
      <div className="dish-foot">
        <span className="price">{formatINR(dish.price)}</span>
        {blockedReason ? (
          <span className="dish-note">Not for you: {blockedReason.toLowerCase()}</span>
        ) : closed ? (
          <span className="dish-note">Restaurant closed</span>
        ) : (
          <QtyControl dish={dish} />
        )}
      </div>
    </article>
  );
}
