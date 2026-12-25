import { GridIcon, LogoutIcon, ReceiptIcon, UserIcon } from "./Icons.jsx";
import Logo from "./Logo.jsx";

const ITEMS = [
  { id: "browse", label: "Browse", Icon: GridIcon },
  { id: "orders", label: "Orders", Icon: ReceiptIcon },
];

export default function Sidebar({ view, onNavigate, onProfile, onLogout, liveOrders }) {
  return (
    <nav className="rail" aria-label="Main">
      <div className="rail-logo">
        <Logo size={42} light markOnly />
      </div>
      <ul className="rail-list">
        {ITEMS.map(({ id, label, Icon }) => (
          <li key={id}>
            <button type="button" className={`rail-item${view === id ? " is-on" : ""}`} aria-current={view === id ? "page" : undefined} onClick={() => onNavigate(id)}>
              <Icon />
              <span>{label}</span>
              {id === "orders" && liveOrders > 0 && <i className="rail-dot" aria-label={`${liveOrders} active`} />}
            </button>
          </li>
        ))}
      </ul>
      <div className="rail-bottom">
        <button type="button" className="rail-item" onClick={onProfile}>
          <UserIcon />
          <span>Profile</span>
        </button>
        <button type="button" className="rail-item" onClick={onLogout}>
          <LogoutIcon />
          <span>Log out</span>
        </button>
      </div>
    </nav>
  );
}
