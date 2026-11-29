import { Link } from "react-router-dom";
import AppCard from "../../components/AppCard.jsx";
import SecurityIndicator from "../../components/SecurityIndicator.jsx";
import useDocumentTitle from "../../hooks/useDocumentTitle.js";

const controls = [
  { title: "Authentication", detail: "Argon2id password hashing and signed Flask sessions." },
  { title: "Authorization", detail: "Server-side RBAC. The browser never decides access." },
  { title: "Payments", detail: "Atomic transfers with form-token replay protection." },
  { title: "Confidentiality", detail: "AES-256-GCM descriptions and HTTPS plus MariaDB TLS." },
  { title: "Integrity", detail: "RSA-2048 signatures on completed transactions." },
  { title: "Monitoring", detail: "IDS alerts, audit events, and encrypted backups." },
];

export default function HomePage() {
  useDocumentTitle("Home");

  return (
    <div className="space-y-8">
      <section className="olee-hero overflow-hidden rounded-2xl border border-base-300 text-neutral-content shadow-sm">
        <div className="grid gap-8 px-6 py-10 lg:grid-cols-[1.15fr_0.85fr] lg:px-10 lg:py-14">
          <div className="space-y-5">
            <p className="text-xs font-semibold uppercase tracking-[0.18em] text-accent">Olee SecureBank</p>
            <h1 className="max-w-xl text-3xl font-semibold leading-tight sm:text-4xl">
              Secure digital banking for a university cybersecurity demonstration
            </h1>
            <p className="max-w-xl text-sm leading-relaxed text-neutral-content/80">
              Olee SecureBank is a controlled teaching prototype. Customers manage assigned accounts,
              transfers, and bills through Flask. Administrators review customers and security activity.
              Secrets, keys, and hashes stay on the server.
            </p>
            <div className="flex flex-wrap items-center gap-3">
              <Link to="/login" className="btn btn-primary">
                Log in
              </Link>
              <Link to="/register" className="btn btn-ghost border border-white/25 text-neutral-content">
                Register
              </Link>
            </div>
            <div className="flex flex-wrap gap-2">
              <SecurityIndicator inverted />
              <p className="inline-flex items-center rounded-full border border-white/20 bg-white/10 px-3 py-1 text-xs">
                University prototype — not a certified production bank
              </p>
            </div>
          </div>
          <div className="rounded-xl border border-white/10 bg-white/5 p-5">
            <p className="text-sm font-semibold">How access works</p>
            <ol className="mt-3 space-y-3 text-sm text-neutral-content/80">
              <li>1. Flask verifies credentials with Argon2id and issues an HttpOnly session cookie.</li>
              <li>2. React renders navigation only. It does not store a role as permission.</li>
              <li>3. Customer and administrator APIs remain protected by server-side RBAC.</li>
            </ol>
            <p className="mt-5 text-xs leading-relaxed text-neutral-content/65">
              Use HTTPS on this local demonstration. The interface does not claim PCI, ISO, or
              production banking certification.
            </p>
          </div>
        </div>
      </section>

      <section>
        <h2 className="mb-4 text-lg font-semibold">Security controls already implemented in Flask</h2>
        <ul className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {controls.map((item) => (
            <li key={item.title} className="rounded-xl border border-base-300 bg-base-100 p-4 shadow-sm">
              <p className="text-sm font-semibold">{item.title}</p>
              <p className="mt-1 text-sm leading-relaxed text-base-content/70">{item.detail}</p>
            </li>
          ))}
        </ul>
      </section>

      <section className="grid gap-4 md:grid-cols-2">
        <AppCard title="Customer workspace" description="Accounts, transfers, bills, and history.">
          <p className="mb-4 text-sm text-base-content/70">
            Layouts load live Flask data. Balances and account numbers appear only when the bank has assigned them.
          </p>
          <Link to="/customer/dashboard" className="btn btn-outline btn-sm">
            Open customer dashboard
          </Link>
        </AppCard>
        <AppCard title="Administrator workspace" description="Customers and security activity.">
          <p className="mb-4 text-sm text-base-content/70">
            IDS alerts and audit events stay visually distinct. Log rows come from Flask and are never invented.
          </p>
          <Link to="/admin/dashboard" className="btn btn-outline btn-sm">
            Open administrator dashboard
          </Link>
        </AppCard>
      </section>
    </div>
  );
}
