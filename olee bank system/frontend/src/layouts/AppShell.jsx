import { NavLink, Outlet, useNavigate } from "react-router-dom";
import AppFooter from "../components/AppFooter.jsx";
import BrandMark from "../components/BrandMark.jsx";
import SecurityIndicator from "../components/SecurityIndicator.jsx";
import SessionStatus from "../components/SessionStatus.jsx";
import SkipLink from "../components/SkipLink.jsx";
import StageNotice from "../components/StageNotice.jsx";
import { useSession } from "../hooks/useSession.jsx";

export default function AppShell({ area, navLabel, drawerId, links }) {
  const { user, logout } = useSession();
  const navigate = useNavigate();

  async function handleLogout() {
    try {
      await logout();
      navigate("/", { replace: true });
    } catch {
      window.location.assign("/login");
    }
  }

  return (
    <div className="drawer lg:drawer-open">
      <input id={drawerId} type="checkbox" className="drawer-toggle" />
      <div className="drawer-content flex min-h-screen min-w-0 flex-col bg-base-200">
        <SkipLink />
        <StageNotice />
        <header className="sticky top-0 z-20 border-b border-base-300 bg-base-100">
          <div className="flex items-center gap-2 px-3 py-3 sm:gap-3 sm:px-4">
            <label htmlFor={drawerId} className="btn btn-ghost btn-square lg:hidden" aria-label={`Open ${navLabel} menu`}>
              <span className="inline-block h-0.5 w-5 bg-current shadow-[0_-6px_0_currentColor,0_6px_0_currentColor]" />
            </label>
            <div className="min-w-0 flex-1">
              <p className="text-xs font-semibold uppercase tracking-wide text-primary">{area}</p>
              <p className="truncate text-sm text-base-content/70">Server-enforced access · navigation only</p>
            </div>
            <div className="hidden md:block">
              <SecurityIndicator />
            </div>
            <SessionStatus compact />
          </div>
        </header>
        <main id="main-content" className="mx-auto w-full min-w-0 max-w-5xl flex-1 px-4 py-6 sm:px-6">
          <Outlet />
        </main>
        <AppFooter />
      </div>
      <div className="drawer-side z-30">
        <label htmlFor={drawerId} className="drawer-overlay" aria-label={`Close ${navLabel} menu`} />
        <aside className="flex min-h-full w-72 flex-col bg-neutral text-neutral-content">
          <div className="border-b border-white/10 px-4 py-5">
            <BrandMark inverted />
          </div>
          <nav className="flex-1 px-3 py-4" aria-label={navLabel}>
            <p className="mb-2 px-3 text-xs font-semibold uppercase tracking-wide text-neutral-content/50">{navLabel}</p>
            <ul className="menu gap-1 p-0">
              {links.map((link) => (
                <li key={link.to}>
                  <NavLink
                    to={link.to}
                    className={({ isActive }) => `olee-sidebar-link ${isActive ? "active" : ""}`}
                    onClick={() => {
                      const checkbox = document.getElementById(drawerId);
                      if (checkbox) {
                        checkbox.checked = false;
                      }
                    }}
                  >
                    {link.label}
                  </NavLink>
                </li>
              ))}
            </ul>
          </nav>
          <div className="space-y-3 border-t border-white/10 px-4 py-4 text-xs text-neutral-content/60">
            <p>Protected by Flask RBAC. The browser does not authorize requests.</p>
            {user ? (
              <button type="button" className="btn btn-ghost btn-sm w-full justify-start text-neutral-content" onClick={handleLogout}>
                Log out
              </button>
            ) : null}
            <NavLink to="/" className="inline-block underline-offset-2 hover:underline">
              Return to public site
            </NavLink>
          </div>
        </aside>
      </div>
    </div>
  );
}
