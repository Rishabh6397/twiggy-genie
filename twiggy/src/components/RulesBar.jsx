import { allergenLabel, dietInfo } from "../constants.js";
import { formatINR } from "../format.js";
import { BanIcon } from "./Icons.jsx";
import VegMark from "./VegMark.jsx";

export default function RulesBar({ user, onEdit }) {
  const diet = dietInfo(user.diet);
  return (
    <section className="rules" aria-label="Rules Genie follows for you">
      <div className="rules-chips">
        <span className="rule">
          <VegMark type={diet.mark} size={15} decorative />
          {diet.label}
        </span>
        {user.allergens.length === 0 ? (
          <span className="rule rule-quiet">No allergens set</span>
        ) : (
          user.allergens.map((a) => (
            <span key={a} className="rule rule-warn">
              <BanIcon width={15} height={15} />
              {allergenLabel(a)}
            </span>
          ))
        )}
        <span className="rule">{formatINR(user.budget)} budget</span>
      </div>
      <button type="button" className="link-btn" onClick={onEdit}>
        Edit rules
      </button>
    </section>
  );
}
