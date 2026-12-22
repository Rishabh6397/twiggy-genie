// Indian packaged-food convention: square outline with a dot (veg) or triangle (non-veg).
const COLORS = { veg: "#0F7A55", egg: "#B07A00", nonveg: "#A8321A" };
const LABELS = { veg: "Vegetarian", egg: "Contains egg", nonveg: "Non-vegetarian" };

// decorative: set when the visible text next to the mark already says the same thing.
export default function VegMark({ type = "veg", size = 16, decorative = false }) {
  const color = COLORS[type] ?? COLORS.veg;
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 16 16"
      className="veg-mark"
      {...(decorative
        ? { "aria-hidden": true, focusable: "false" }
        : { role: "img", "aria-label": LABELS[type] ?? LABELS.veg })}
    >
      <rect x="1" y="1" width="14" height="14" rx="2.5" fill="#fff" stroke={color} strokeWidth="1.5" />
      {type === "nonveg" ? (
        <path d="M8 4.3 11.9 11.4H4.1z" fill={color} />
      ) : (
        <circle cx="8" cy="8" r="3.2" fill={color} />
      )}
    </svg>
  );
}
