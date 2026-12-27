import { useState } from "react";
import { api } from "../api.js";
import { cuisineLook, mealName, SORTS } from "../constants.js";
import { firstName } from "../format.js";
import { useDebounced, useQuery } from "../hooks.js";
import DishCard from "./DishCard.jsx";
import { SearchIcon, SparkIcon } from "./Icons.jsx";
import RestaurantCard from "./RestaurantCard.jsx";
import RestaurantMenu from "./RestaurantMenu.jsx";
import RulesBar from "./RulesBar.jsx";

export default function BrowsePage({ user, onEditRules, onAskGenie }) {
  const [meal] = useState(() => mealName(new Date()));
  const [text, setText] = useState("");
  const q = useDebounced(text.trim(), 300);
  const [cuisine, setCuisine] = useState("");
  const [sort, setSort] = useState("relevance");
  const [mode, setMode] = useState("dishes");
  const [restaurantId, setRestaurantId] = useState(null);

  // Results depend on the profile, so it is part of every request key.
  const profileKey = `${user.diet}|${user.allergens.join(",")}|${user.city}|${user.address}`;
  const cuisines = useQuery(`cuisines|${user.city}`, api.cuisines);
  const dishes = useQuery(
    mode === "dishes" && !restaurantId ? `dishes|${q}|${cuisine}|${sort}|${profileKey}` : null,
    () => api.dishes({ q, cuisine, sort, limit: 60 }),
  );
  const restaurants = useQuery(
    mode === "restaurants" && !restaurantId ? `rests|${q}|${cuisine}|${profileKey}` : null,
    () => api.restaurants({ q, cuisine, sort: "rating" }),
  );

  const noCuisines = Array.isArray(cuisines.data) && cuisines.data.length === 0;
  const health = useQuery(noCuisines ? "health" : null, api.health);
  const menuEmpty = noCuisines && health.data?.dishes === 0;

  const openRestaurant = (id) => setRestaurantId(id);
  const list = mode === "dishes" ? dishes : restaurants;
  const count = list.data?.length ?? 0;

  return (
    <div className="browse">
      <header className="browse-head">
        <div>
          <p className="eyebrow">Delivering in {user.city || "your city"}</p>
          <h1>
            Hi {firstName(user.name)}, what&rsquo;s for {meal}?
          </h1>
        </div>
        <form className="search" role="search" onSubmit={(e) => e.preventDefault()}>
          <input
            type="search"
            value={text}
            onChange={(e) => {
              setText(e.target.value);
              setRestaurantId(null);
            }}
            placeholder="Search a dish, cuisine or restaurant"
            aria-label="Search"
          />
          <span className="search-btn" aria-hidden="true">
            <SearchIcon width={20} height={20} />
          </span>
        </form>
      </header>

      <RulesBar user={user} onEdit={onEditRules} />

      {restaurantId ? (
        <RestaurantMenu restaurantId={restaurantId} profileKey={profileKey} onBack={() => setRestaurantId(null)} />
      ) : (
        <>
          <section aria-label="Cuisines">
            <div className="cats">
              <button type="button" className={`cat${cuisine === "" ? " is-on" : ""}`} onClick={() => setCuisine("")} aria-pressed={cuisine === ""}>
                <span className="cat-plate" style={{ "--hue": "#9b8cc0" }}>🍽️</span>
                <span>All</span>
              </button>
              {(cuisines.data ?? []).map((c) => {
                const look = cuisineLook(c.cuisine);
                return (
                  <button
                    key={c.cuisine}
                    type="button"
                    className={`cat${cuisine === c.cuisine ? " is-on" : ""}`}
                    onClick={() => setCuisine(cuisine === c.cuisine ? "" : c.cuisine)}
                    aria-pressed={cuisine === c.cuisine}
                  >
                    <span className="cat-plate" style={{ "--hue": look.hue }}>{look.emoji}</span>
                    <span>{c.cuisine}</span>
                  </button>
                );
              })}
            </div>
          </section>

          <div className="controls">
            <div className="segmented segmented-sm" role="tablist" aria-label="Browse by">
              <button type="button" role="tab" aria-selected={mode === "dishes"} className={mode === "dishes" ? "is-active" : ""} onClick={() => setMode("dishes")}>
                Dishes
              </button>
              <button type="button" role="tab" aria-selected={mode === "restaurants"} className={mode === "restaurants" ? "is-active" : ""} onClick={() => setMode("restaurants")}>
                Restaurants
              </button>
            </div>
            <p className="result-count" role="status">
              {list.loading && !list.data ? "Loading…" : `${count} ${mode === "dishes" ? "dishes" : "restaurants"}`}
            </p>
            {mode === "dishes" && (
              <label className="sort">
                <span className="sr-only">Sort by</span>
                <select value={sort} onChange={(e) => setSort(e.target.value)}>
                  {SORTS.map((s) => (
                    <option key={s.value} value={s.value}>
                      {s.label}
                    </option>
                  ))}
                </select>
              </label>
            )}
          </div>

          {list.error && <div className="notice notice-error" role="alert">{list.error.message}</div>}

          {menuEmpty && (
            <div className="notice notice-warn" role="alert">
              The menu isn&rsquo;t loaded in the database yet. Restart the backend (it loads the restaurants and
              dishes on start), or run <code>python -m app.db.seed</code> in the backend folder.
            </div>
          )}
          {noCuisines && !menuEmpty && health.data && (
            <div className="notice notice-warn" role="status">
              No restaurants serve {user.city || "this city"} yet. Twiggy delivers in Bengaluru, Mumbai, Delhi,
              Hyderabad, Chennai and Pune. You can change your city under Edit.
            </div>
          )}

          {count === 0 && !list.loading && !list.error && (
            <div className="empty">
              <p className="empty-title">Nothing matches that</p>
              <p className="muted">Only dishes that fit your diet and allergens are shown. Try another word, or ask Genie.</p>
              <button type="button" className="btn btn-ghost" onClick={onAskGenie}>
                <SparkIcon width={16} height={16} /> Ask Genie
              </button>
            </div>
          )}

          {mode === "dishes" ? (
            <div className={`dish-grid${list.loading ? " is-loading" : ""}`}>
              {(dishes.data ?? []).map((d) => (
                <DishCard key={d.id} dish={d} onOpenRestaurant={openRestaurant} />
              ))}
            </div>
          ) : (
            <div className={`rest-grid${list.loading ? " is-loading" : ""}`}>
              {(restaurants.data ?? []).map((r) => (
                <RestaurantCard key={r.id} restaurant={r} onOpen={openRestaurant} />
              ))}
            </div>
          )}
        </>
      )}
    </div>
  );
}
