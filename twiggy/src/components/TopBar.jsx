import { useEffect, useRef, useState } from "react";
import { initials } from "../format.js";
import { BagIcon, EditIcon, LogoutIcon, PinIcon } from "./Icons.jsx";
import Logo from "./Logo.jsx";

export default function TopBar({ user, cartCount, onOpenCart, onEditProfile, onLogout }) {
  const [menuOpen, setMenuOpen] = useState(false);
  const menuRef = useRef(null);

  useEffect(() => {
    if (!menuOpen) return undefined;
    const onPointer = (e) => {
      if (menuRef.current && !menuRef.current.contains(e.target)) setMenuOpen(false);
    };
    const onKey = (e) => e.key === "Escape" && setMenuOpen(false);
    document.addEventListener("pointerdown", onPointer);
    document.addEventListener("keydown", onKey);
    return () => {
      document.removeEventListener("pointerdown", onPointer);
      document.removeEventListener("keydown", onKey);
    };
  }, [menuOpen]);

  const where = [user.address, user.city].filter(Boolean).join(", ");

  return (
    <header className="topbar">
      <Logo size={30} light />

      <button type="button" className="where" onClick={onEditProfile}>
        <PinIcon width={18} height={18} />
        <span className="where-text">{where || "Add a delivery address"}</span>
      </button>

      <div className="topbar-actions">
        <button type="button" className="icon-btn bag-btn" onClick={onOpenCart} aria-label={`Open cart, ${cartCount} items`}>
          <BagIcon />
          {cartCount > 0 && <span className="badge">{cartCount}</span>}
        </button>

        <div className="menu" ref={menuRef}>
          <button
            type="button"
            className="avatar"
            aria-haspopup="menu"
            aria-expanded={menuOpen}
            aria-label="Account menu"
            onClick={() => setMenuOpen((o) => !o)}
          >
            {initials(user.name, user.email)}
          </button>
          {menuOpen && (
            <div className="menu-panel" role="menu">
              <div className="menu-who">
                <strong>{user.name || "Your account"}</strong>
                <span>{user.email}</span>
              </div>
              <button
                type="button"
                role="menuitem"
                onClick={() => {
                  setMenuOpen(false);
                  onEditProfile();
                }}
              >
                <EditIcon width={18} height={18} /> Edit profile
              </button>
              <button type="button" role="menuitem" onClick={onLogout}>
                <LogoutIcon width={18} height={18} /> Log out
              </button>
            </div>
          )}
        </div>
      </div>
    </header>
  );
}
