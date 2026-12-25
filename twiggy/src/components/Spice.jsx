export default function Spice({ level }) {
  const label = level === 0 ? "Not spicy" : `Spice level ${level} of 5`;
  return (
    <span className="spice" role="img" aria-label={label} title={label}>
      {[1, 2, 3, 4, 5].map((n) => (
        <i key={n} className={n <= level ? "on" : ""} />
      ))}
    </span>
  );
}
