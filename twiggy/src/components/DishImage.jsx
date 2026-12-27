import { useState } from "react";

// Words that describe the portion, not the food, so they make poor photo search terms.
const FILLER = new Set([
  "large", "regular", "small", "medium", "combo", "special", "mini", "half", "full", "plate",
  "platter", "portion", "family", "single", "double", "extra", "classic", "bowl", "with", "and", "the",
]);

function photoUrl(name, id, size) {
  const words = name
    .toLowerCase()
    .replace(/\(.*?\)/g, " ")
    .replace(/[^a-z\s]/g, " ")
    .split(/\s+/)
    .filter((w) => w.length > 2 && !FILLER.has(w));
  const tags = words.slice(0, 2).join(",") || "food";
  const lock = Number(String(id).replace(/\D/g, "")) || 1; // same dish always gets the same photo
  return `https://loremflickr.com/${size}/${size}/${encodeURIComponent(tags)}?lock=${lock}`;
}

/**
 * Round food photo. The emoji stays underneath, so offline, or if the photo
 * fails to load, the card still looks complete.
 */
export default function DishImage({ name, id, emoji, size = 240 }) {
  const [state, setState] = useState("loading"); // loading | ready | failed
  return (
    <span className="photo" aria-hidden="true">
      <span className="photo-emoji">{emoji}</span>
      {state !== "failed" && (
        <img
          src={photoUrl(name, id, size)}
          alt=""
          loading="lazy"
          referrerPolicy="no-referrer"
          className={state === "ready" ? "is-ready" : ""}
          onLoad={() => setState("ready")}
          onError={() => setState("failed")}
        />
      )}
    </span>
  );
}
