import { useState } from "react";
import { useAuth } from "../auth/useAuth.js";
import HeroPanel from "./HeroPanel.jsx";
import ProfileFields from "./ProfileFields.jsx";

const EMPTY_PROFILE = { name: "", city: "", address: "", diet: "veg", allergens: [], budget: 500 };

export default function AuthPage() {
  const { login, signup } = useAuth();
  const [mode, setMode] = useState("login"); // login | signup
  const [step, setStep] = useState(1); // signup only
  const [account, setAccount] = useState({ email: "", password: "" });
  const [profile, setProfile] = useState(EMPTY_PROFILE);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  const switchMode = (next) => {
    setMode(next);
    setStep(1);
    setError("");
  };

  async function run(action) {
    setBusy(true);
    setError("");
    try {
      await action();
    } catch (err) {
      setError(
        err.status === 409
          ? "An account with this email already exists. Log in instead."
          : err.message,
      );
      setBusy(false);
    }
  }

  const onLogin = (e) => {
    e.preventDefault();
    run(() => login(account.email.trim(), account.password));
  };

  const onAccountNext = (e) => {
    e.preventDefault();
    setError("");
    setStep(2);
  };

  const onSignup = (e) => {
    e.preventDefault();
    run(() =>
      signup({
        email: account.email.trim(),
        password: account.password,
        ...profile,
        budget: Number(profile.budget) || 0,
      }),
    );
  };

  return (
    <div className="auth">
      <HeroPanel />

      <main className="auth-main">
        <div className="auth-card">
          <div className="segmented" role="tablist" aria-label="Account">
            <button
              type="button"
              role="tab"
              aria-selected={mode === "login"}
              className={mode === "login" ? "is-active" : ""}
              onClick={() => switchMode("login")}
            >
              Log in
            </button>
            <button
              type="button"
              role="tab"
              aria-selected={mode === "signup"}
              className={mode === "signup" ? "is-active" : ""}
              onClick={() => switchMode("signup")}
            >
              Create account
            </button>
          </div>

          {error && (
            <div className="notice notice-error" role="alert">
              {error}
            </div>
          )}

          {mode === "login" && (
            <form className="stack" onSubmit={onLogin}>
              <h2>Welcome back</h2>
              <label className="field">
                <span className="field-label">Email</span>
                <input
                  type="email"
                  value={account.email}
                  onChange={(e) => setAccount({ ...account, email: e.target.value })}
                  autoComplete="email"
                  required
                />
              </label>
              <label className="field">
                <span className="field-label">Password</span>
                <input
                  type="password"
                  value={account.password}
                  onChange={(e) => setAccount({ ...account, password: e.target.value })}
                  autoComplete="current-password"
                  required
                />
              </label>
              <button className="btn btn-primary btn-block" disabled={busy}>
                {busy ? "Logging in…" : "Log in"}
              </button>
            </form>
          )}

          {mode === "signup" && step === 1 && (
            <form className="stack" onSubmit={onAccountNext}>
              <div>
                <p className="step-label">Step 1 of 2</p>
                <h2>Create your account</h2>
              </div>
              <label className="field">
                <span className="field-label">Email</span>
                <input
                  type="email"
                  value={account.email}
                  onChange={(e) => setAccount({ ...account, email: e.target.value })}
                  autoComplete="email"
                  required
                />
              </label>
              <label className="field">
                <span className="field-label">Password</span>
                <input
                  type="password"
                  value={account.password}
                  onChange={(e) => setAccount({ ...account, password: e.target.value })}
                  autoComplete="new-password"
                  minLength={8}
                  maxLength={72}
                  required
                />
                <span className="field-hint">At least 8 characters.</span>
              </label>
              <button className="btn btn-primary btn-block">Continue</button>
            </form>
          )}

          {mode === "signup" && step === 2 && (
            <form className="stack" onSubmit={onSignup}>
              <div>
                <p className="step-label">Step 2 of 2</p>
                <h2>Set your food rules</h2>
                <p className="muted">Genie follows these on every order. You can change them later.</p>
              </div>
              <ProfileFields value={profile} onChange={setProfile} />
              <div className="btn-row">
                <button type="button" className="btn btn-ghost" onClick={() => setStep(1)} disabled={busy}>
                  Back
                </button>
                <button className="btn btn-primary" disabled={busy}>
                  {busy ? "Creating account…" : "Create account"}
                </button>
              </div>
            </form>
          )}
        </div>
      </main>
    </div>
  );
}
