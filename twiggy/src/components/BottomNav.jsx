import { BagIcon, GridIcon, ReceiptIcon, SparkIcon } from "./Icons.jsx";

// Phone navigation. Genie and Cart open the side panel as a full-screen sheet.
export default function BottomNav({ view, sideOpen, sideTab, cartCount, onBrowse, onOrders, onPanel }) {
  const item = (on, onClick, Icon, label, badge) => (
    <button type="button" className={`tab-item${on ? " is-on" : ""}`} aria-current={on ? "page" : undefined} onClick={onClick}>
      <Icon />
      <span>{label}</span>
      {badge > 0 && <i className="tab-badge">{badge}</i>}
    </button>
  );
  return (
    <nav className="bottom-nav" aria-label="Main">
      {item(view === "browse" && !sideOpen, onBrowse, GridIcon, "Browse")}
      {item(sideOpen && sideTab === "genie", () => onPanel("genie"), SparkIcon, "Genie")}
      {item(sideOpen && sideTab === "cart", () => onPanel("cart"), BagIcon, "Cart", cartCount)}
      {item(view === "orders" && !sideOpen, onOrders, ReceiptIcon, "Orders")}
    </nav>
  );
}
