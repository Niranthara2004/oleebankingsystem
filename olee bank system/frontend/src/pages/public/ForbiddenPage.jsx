import { Link } from "react-router-dom";
import AppCard from "../../components/AppCard.jsx";
import useDocumentTitle from "../../hooks/useDocumentTitle.js";

export default function ForbiddenPage() {
  useDocumentTitle("Access denied");

  return (
    <div className="mx-auto max-w-lg">
      <AppCard>
        <p className="badge badge-error badge-outline">403</p>
        <h1 className="mt-3 text-2xl font-semibold">Access denied</h1>
        <p className="mt-2 text-sm leading-relaxed text-base-content/70">
          You do not have permission to open this area. Flask RBAC returns HTTP 403 and records the event.
          This page is only the user-facing layout.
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
