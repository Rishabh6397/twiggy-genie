import { useState } from "react";
import { useAuth } from "../auth/useAuth.js";
import CartPanel from "./CartPanel.jsx";
import Chat from "./Chat.jsx";
import ProfileDrawer from "./ProfileDrawer.jsx";
import RulesBar from "./RulesBar.jsx";
import TopBar from "./TopBar.jsx";

// The cart will be filled from the backend in a later step.
const EMPTY_CART = { restaurant: null, items: [] };

export default function Shell() {
  const { user, logout, saveProfile } = useAuth();
  const [drawerOpen, setDrawerOpen] = useState(false);
  const [cartOpen, setCartOpen] = useState(false);
  const cart = EMPTY_CART;

  return (
    <div className="shell">
      <TopBar
        user={user}
        cartCount={cart.items.length}
        onOpenCart={() => setCartOpen(true)}
        onEditProfile={() => setDrawerOpen(true)}
        onLogout={logout}
      />
      <div className="workspace">
        <main className="main">
          <RulesBar user={user} onEdit={() => setDrawerOpen(true)} />
          <Chat user={user} />
        </main>
        <CartPanel cart={cart} open={cartOpen} onClose={() => setCartOpen(false)} />
      </div>
      <ProfileDrawer
        open={drawerOpen}
        user={user}
        onSave={saveProfile}
        onClose={() => setDrawerOpen(false)}
      />
    </div>
  );
}
