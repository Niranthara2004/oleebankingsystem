import { NavLink, Outlet } from "react-router-dom";
import AppFooter from "../components/AppFooter.jsx";
import BrandMark from "../components/BrandMark.jsx";
import SecurityIndicator from "../components/SecurityIndicator.jsx";
import SessionStatus from "../components/SessionStatus.jsx";
import SkipLink from "../components/SkipLink.jsx";
import StageNotice from "../components/StageNotice.jsx";
import { useSession } from "../hooks/useSession.jsx";

export default function PublicLayout() {
  const { user } = useSession();
  const workspace =
    user?.role === "administrator" ? { to: "/admin/dashboard", label: "Admin dashboard" } : { to: "/customer/dashboard", label: "Customer dashboard" };
  const links = user
    ? [
        { to: "/", label: "Home" },
        { to: workspace.to, label: workspace.label },
      ]
    : [
        { to: "/", label: "Home" },
        { to: "/login", label: "Log in" },
        { to: "/register", label: "Register" },
      ];

  return (
    <div className="flex min-h-screen min-w-0 flex-col bg-base-200">
      <SkipLink />
      <StageNotice />
      <header className="border-b border-base-300 bg-base-100">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center gap-3 px-4 py-3">
          <BrandMark compact />
          <div className="hidden lg:block">
            <SecurityIndicator />
          </div>
          <div className="ml-auto flex min-w-0 items-center gap-2">
            {user ? <SessionStatus compact /> : null}
            <nav aria-label="Public">
              <ul className="flex flex-wrap items-center gap-1">
                {links.map((link) => (
                  <li key={link.to}>
                    <NavLink
                      to={link.to}
                      end={link.to === "/"}
                      className={({ isActive }) => `btn btn-ghost btn-sm ${isActive ? "btn-active" : ""}`}
                    >
                      {link.label}
                    </NavLink>
                  </li>
                ))}
              </ul>
            </nav>
          </div>
        </div>
      </header>
      <main id="main-content" className="mx-auto w-full min-w-0 max-w-6xl flex-1 px-4 py-8 sm:px-6">
        <Outlet />
      </main>
      <AppFooter />
    </div>
  );
}
