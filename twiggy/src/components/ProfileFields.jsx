import { useId } from "react";
import {
  ALLERGENS,
  BUDGET_MAX,
  BUDGET_MIN,
  BUDGET_STEP,
  CITIES,
  DIETS,
} from "../constants.js";
import { formatINR } from "../format.js";
import { CheckIcon } from "./Icons.jsx";
import VegMark from "./VegMark.jsx";

// Shared by sign-up (step 2) and the Edit profile drawer.
export default function ProfileFields({ value, onChange }) {
  const uid = useId();
  const set = (patch) => onChange({ ...value, ...patch });

  const toggleAllergen = (a) =>
    set({
      allergens: value.allergens.includes(a)
        ? value.allergens.filter((x) => x !== a)
        : [...value.allergens, a],
    });

  const budget = Number(value.budget) || 0;

  return (
    <div className="stack">
      <div className="grid-2">
        <label className="field">
          <span className="field-label">Name</span>
          <input
            value={value.name}
            onChange={(e) => set({ name: e.target.value })}
            autoComplete="name"
            maxLength={100}
            required
          />
        </label>
        <label className="field">
          <span className="field-label">City</span>
          <select value={value.city} onChange={(e) => set({ city: e.target.value })} required>
            <option value="" disabled>
              Choose a city
            </option>
            {CITIES.map((c) => (
              <option key={c}>{c}</option>
            ))}
          </select>
        </label>
      </div>

      <label className="field">
        <span className="field-label">Delivery address</span>
        <input
          value={value.address}
          onChange={(e) => set({ address: e.target.value })}
          autoComplete="street-address"
          maxLength={255}
          required
        />
        <span className="field-hint">Used to estimate how long delivery will take.</span>
      </label>

      <fieldset className="fieldset">
        <legend>Diet</legend>
        <div className="diet-grid">
          {DIETS.map((d) => (
            <label key={d.value} className="tile">
              <input
                type="radio"
                name={`${uid}-diet`}
                value={d.value}
                checked={value.diet === d.value}
                onChange={() => set({ diet: d.value })}
              />
              <VegMark type={d.mark} decorative />
              <span className="tile-text">
                <span className="tile-title">{d.label}</span>
                <span className="tile-hint">{d.hint}</span>
              </span>
            </label>
          ))}
        </div>
      </fieldset>

      <fieldset className="fieldset">
        <legend>Allergens</legend>
        <p className="field-hint">Genie will never add a dish that contains these.</p>
        <div className="chips">
          {ALLERGENS.map((a) => {
            const on = value.allergens.includes(a.value);
            return (
              <label key={a.value} className={`chip-toggle${on ? " is-on" : ""}`}>
                <input type="checkbox" checked={on} onChange={() => toggleAllergen(a.value)} />
                {on && <CheckIcon width={14} height={14} />}
                {a.label}
              </label>
            );
          })}
        </div>
      </fieldset>

      <fieldset className="fieldset">
        <legend>Default budget per order</legend>
        <div className="budget">
          <input
            type="range"
            min={BUDGET_MIN}
            max={BUDGET_MAX}
            step={BUDGET_STEP}
            value={Math.min(Math.max(budget, BUDGET_MIN), BUDGET_MAX)}
            onChange={(e) => set({ budget: Number(e.target.value) })}
            aria-label="Default budget slider"
          />
          <label className="budget-input">
            <span aria-hidden="true">₹</span>
            <input
              type="number"
              min="0"
              step={BUDGET_STEP}
              value={value.budget}
              onChange={(e) => set({ budget: e.target.value === "" ? "" : Number(e.target.value) })}
              aria-label="Default budget in rupees"
              required
            />
          </label>
        </div>
        <p className="field-hint">
          Currently {formatINR(budget)}. Say a different limit in chat and Genie will use that
          instead. Genie always asks before placing an order above ₹2,000.
        </p>
      </fieldset>
    </div>
  );
}
