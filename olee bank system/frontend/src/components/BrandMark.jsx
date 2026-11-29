import { Link } from "react-router-dom";

export default function BrandMark({ compact = false, inverted = false }) {
  return (
    <Link to="/" className={`flex min-w-0 items-center gap-3 no-underline ${inverted ? "text-primary-content" : "text-base-content"}`}>
      <span
        className={`inline-flex h-10 w-10 shrink-0 items-center justify-center rounded-lg text-sm font-semibold tracking-wide ${
          inverted ? "bg-white/15 text-primary-content" : "bg-primary text-primary-content"
        }`}
        aria-hidden="true"
      >
        OS
      </span>
      <span className={compact ? "hidden min-w-0 sm:block" : "block min-w-0"}>
        <span className="block truncate text-base font-semibold leading-tight">Olee SecureBank</span>
        <span className={`block truncate text-xs ${inverted ? "text-primary-content/70" : "text-base-content/60"}`}>
          Secure banking prototype
        </span>
      </span>
    </Link>
  );
}
