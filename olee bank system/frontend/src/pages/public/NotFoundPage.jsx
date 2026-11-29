import { Link } from "react-router-dom";
import AppCard from "../../components/AppCard.jsx";
import useDocumentTitle from "../../hooks/useDocumentTitle.js";

export default function NotFoundPage() {
  useDocumentTitle("Page not found");

  return (
    <div className="mx-auto max-w-lg">
      <AppCard>
        <p className="badge badge-ghost">404</p>
        <h1 className="mt-3 text-2xl font-semibold">Page not found</h1>
        <p className="mt-2 text-sm leading-relaxed text-base-content/70">
          That address is not part of the Olee SecureBank prototype. Sensitive paths are not published as
          frontend routes.
        </p>
        <div className="mt-6 flex flex-wrap gap-2">
          <Link to="/" className="btn btn-primary">
            Return home
          </Link>
          <Link to="/login" className="btn btn-outline">
            Log in
          </Link>
        </div>
      </AppCard>
    </div>
  );
}
