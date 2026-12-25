export default function Logo({ size = 32, light = false, markOnly = false }) {
  return (
    <span className={`logo${light ? " logo-light" : ""}`}>
      <svg viewBox="0 0 40 40" width={size} height={size} aria-hidden="true" focusable="false">
        <circle cx="20" cy="20" r="19" className="logo-plate" />
        <circle cx="20" cy="20" r="13" className="logo-rim" />
        <path
          className="logo-spark"
          d="M20 9c.9 6.2 4.8 10.1 11 11-6.2.9-10.1 4.8-11 11-.9-6.2-4.8-10.1-11-11 6.2-.9 10.1-4.8 11-11z"
        />
      </svg>
      {!markOnly && (
        <span className="logo-word" style={{ fontSize: size * 0.72 }}>
          twiggy
        </span>
      )}
    </span>
  );
}
