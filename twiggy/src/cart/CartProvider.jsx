import { useCallback, useEffect, useMemo, useState } from "react";
import { api } from "../api.js";
import { useAuth } from "../auth/useAuth.js";
import { useToast } from "../toast/useToast.js";
import { CartContext } from "./CartContext.js";
import { EMPTY_CART } from "./emptyCart.js";

export function CartProvider({ children }) {
  const { user } = useAuth();
  const toast = useToast();
  const [cart, setCart] = useState(EMPTY_CART);
  const [busyId, setBusyId] = useState(null);
  const [conflict, setConflict] = useState(null); // asked to start a cart from a second restaurant

  // Reload when the profile changes: a new allergen can make a cart item unsafe.
  useEffect(() => {
    let cancelled = false;
    api
      .cart()
      .then((c) => !cancelled && setCart(c))
      .catch(() => {});
    return () => {
      cancelled = true;
    };
  }, [user]);

  const refresh = useCallback(async () => {
    try {
      setCart(await api.cart());
    } catch {
      /* keep what we have */
    }
  }, []);

  const add = useCallback(
    async (dish, { replace = false } = {}) => {
      setBusyId(dish.id);
      try {
        setCart(await api.addToCart(dish.id, 1, replace));
        setConflict(null);
        return true;
      } catch (err) {
        if (err.code === "different_restaurant") setConflict({ dish, message: err.message });
        else toast.error(err.message);
        return false;
      } finally {
        setBusyId(null);
      }
    },
    [toast],
  );

  const setQty = useCallback(
    async (dishId, qty) => {
      setBusyId(dishId);
      try {
        setCart(await api.setQty(dishId, qty));
      } catch (err) {
        toast.error(err.message);
      } finally {
        setBusyId(null);
      }
    },
    [toast],
  );

  const clear = useCallback(async () => {
    try {
      setCart(await api.clearCart());
    } catch (err) {
      toast.error(err.message);
    }
  }, [toast]);

  const value = useMemo(
    () => ({ cart, busyId, conflict, dismissConflict: () => setConflict(null), add, setQty, clear, refresh }),
    [cart, busyId, conflict, add, setQty, clear, refresh],
  );

  return <CartContext.Provider value={value}>{children}</CartContext.Provider>;
}
