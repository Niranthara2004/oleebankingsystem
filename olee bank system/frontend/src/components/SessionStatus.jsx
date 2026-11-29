import { useNavigate } from "react-router-dom";
import { useSession } from "../hooks/useSession.jsx";

export default function SessionStatus({ compact = false }) {
  const navigate = useNavigate();
  const { user, ready, logout } = useSession();
  const initial = user?.full_name?.trim()?.charAt(0)?.toUpperCase() || "—";

  async function handleLogout() {
    try {
      await logout();
      navigate("/", { replace: true });
    } catch {
      window.location.assign("/login");
    }
  }

  return (
    <div className="flex min-w-0 items-center gap-2 rounded-lg border border-base-300 bg-base-100 px-2 py-1.5 sm:gap-3 sm:px-3 sm:py-2">
      <span
        className="inline-flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-primary text-xs font-semibold text-primary-content"
        aria-hidden="true"
      >
        {initial}
      </span>
      <span className={compact ? "hidden min-w-0 sm:block" : "min-w-0"}>
        <span className="block truncate text-sm font-medium">
          {!ready ? "Checking session" : user ? user.full_name : "Not signed in"}
        </span>
        <span className="block truncate text-xs text-base-content/60">
          {user ? "Signed-in Flask session" : "Flask session required"}
        </span>
      </span>
      {user ? (
        <button type="button" className="btn btn-ghost btn-xs" onClick={handleLogout}>
          Log out
        </button>
      ) : null}
    </div>
  );
}
