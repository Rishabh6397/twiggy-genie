import { useState } from "react";
import { api } from "../api.js";
import { useAuth } from "../auth/useAuth.js";
import { CartProvider } from "../cart/CartProvider.jsx";
import { useCart } from "../cart/useCart.js";
import { useQuery } from "../hooks.js";
import BottomNav from "./BottomNav.jsx";
import BrowsePage from "./BrowsePage.jsx";
import CartPanel from "./CartPanel.jsx";
import GeniePanel from "./GeniePanel.jsx";
import { CloseIcon } from "./Icons.jsx";
import OrdersPage from "./OrdersPage.jsx";
import PreviewModal from "./PreviewModal.jsx";
import ProfileDrawer from "./ProfileDrawer.jsx";
import ReplaceCartDialog from "./ReplaceCartDialog.jsx";
import Sidebar from "./Sidebar.jsx";

function ShellInner() {
  const { user, logout, saveProfile } = useAuth();
  const { cart } = useCart();
  const [view, setView] = useState("browse");
  const [tab, setTab] = useState("genie");
  const [sideOpen, setSideOpen] = useState(false); // phones only: the panel is a sheet
  const [drawer, setDrawer] = useState(false);
  const [reviewing, setReviewing] = useState(false);

  const orders = useQuery(`orders-badge|${view}`, api.orders);
  const liveOrders = (orders.data ?? []).filter((o) => o.status !== "DELIVERED" && o.status !== "CANCELLED").length;

  const openPanel = (t) => {
    setTab(t);
    setSideOpen(true);
  };

  return (
    <div className="app">
      <Sidebar view={view} onNavigate={(v) => { setView(v); setSideOpen(false); }} onProfile={() => setDrawer(true)} onLogout={logout} liveOrders={liveOrders} />

      <main className="stage">
        {view === "browse" ? (
          <BrowsePage user={user} onEditRules={() => setDrawer(true)} onAskGenie={() => openPanel("genie")} />
        ) : (
          <OrdersPage onBrowse={() => setView("browse")} />
        )}
      </main>

      <aside className={`side${sideOpen ? " is-open" : ""}`}>
        <div className="side-tabs" role="tablist" aria-label="Assistant and cart">
          <button type="button" role="tab" aria-selected={tab === "genie"} className={tab === "genie" ? "is-on" : ""} onClick={() => setTab("genie")}>
            Genie
          </button>
          <button type="button" role="tab" aria-selected={tab === "cart"} className={tab === "cart" ? "is-on" : ""} onClick={() => setTab("cart")}>
            Cart{cart.item_count > 0 && <i className="tab-badge">{cart.item_count}</i>}
          </button>
          <button type="button" className="icon-btn side-close" onClick={() => setSideOpen(false)} aria-label="Close panel">
            <CloseIcon />
          </button>
        </div>
        <GeniePanel user={user} hidden={tab !== "genie"} onOpenCart={() => setTab("cart")} />
        <CartPanel user={user} hidden={tab !== "cart"} onReview={() => setReviewing(true)} onEditAddress={() => setDrawer(true)} />
      </aside>

      <BottomNav
        view={view}
        sideOpen={sideOpen}
        sideTab={tab}
        cartCount={cart.item_count}
        onBrowse={() => { setView("browse"); setSideOpen(false); }}
        onOrders={() => { setView("orders"); setSideOpen(false); }}
        onPanel={openPanel}
      />

      <ProfileDrawer open={drawer} user={user} onSave={saveProfile} onClose={() => setDrawer(false)} />
      <ReplaceCartDialog />
      <PreviewModal
        open={reviewing}
        onClose={() => setReviewing(false)}
        onPlaced={() => {
          setReviewing(false);
          setSideOpen(false);
          setView("orders");
        }}
      />
    </div>
  );
}

export default function Shell() {
  return (
    <CartProvider>
      <ShellInner />
    </CartProvider>
  );
}
