import { useAuth } from "./auth/useAuth.js";
import AuthPage from "./components/AuthPage.jsx";
import Logo from "./components/Logo.jsx";
import Shell from "./components/Shell.jsx";

function Splash({ children }) {
  return (
    <main className="splash">
      <Logo size={44} light />
      {children}
    </main>
  );
}

export default function App() {
  const { status, error, retry } = useAuth();

  if (status === "loading") {
    return (
      <Splash>
        <p role="status">Getting your account ready…</p>
      </Splash>
    );
  }

  if (status === "error") {
    return (
      <Splash>
        <p role="alert">{error}</p>
        <button type="button" className="btn btn-primary" onClick={retry}>
          Try again
        </button>
      </Splash>
    );
  }

  if (status === "anon") return <AuthPage />;
  return <Shell />;
}
