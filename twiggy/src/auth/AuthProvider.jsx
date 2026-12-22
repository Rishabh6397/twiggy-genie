import { useCallback, useEffect, useMemo, useState } from "react";
import { api, tokenStore } from "../api.js";
import { AuthContext } from "./AuthContext.js";

// status: "loading" | "anon" | "authed" | "error"
export function AuthProvider({ children }) {
  const [state, setState] = useState(() => ({
    status: tokenStore.get() ? "loading" : "anon",
    user: null,
    error: "",
  }));
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    if (!tokenStore.get()) return undefined;
    let cancelled = false;
    api
      .me()
      .then((user) => {
        if (!cancelled) setState({ status: "authed", user, error: "" });
      })
      .catch((err) => {
        if (cancelled) return;
        if (err.status === 401) {
          tokenStore.clear();
          setState({ status: "anon", user: null, error: "" });
        } else {
          setState({ status: "error", user: null, error: err.message });
        }
      });
    return () => {
      cancelled = true;
    };
  }, [attempt]);

  const retry = useCallback(() => {
    setState({ status: "loading", user: null, error: "" });
    setAttempt((n) => n + 1);
  }, []);

  const startSession = useCallback(({ token, user }) => {
    tokenStore.set(token);
    setState({ status: "authed", user, error: "" });
  }, []);

  const login = useCallback(
    async (email, password) => startSession(await api.login(email, password)),
    [startSession],
  );

  const signup = useCallback(
    async (payload) => startSession(await api.signup(payload)),
    [startSession],
  );

  const logout = useCallback(() => {
    tokenStore.clear();
    setState({ status: "anon", user: null, error: "" });
  }, []);

  const saveProfile = useCallback(async (fields) => {
    const user = await api.updateProfile(fields);
    setState((s) => ({ ...s, user }));
  }, []);

  const value = useMemo(
    () => ({ ...state, login, signup, logout, saveProfile, retry }),
    [state, login, signup, logout, saveProfile, retry],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}
