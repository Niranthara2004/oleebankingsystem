import { useCallback } from "react";
import { Link } from "react-router-dom";
import AppCard from "../../components/AppCard.jsx";
import ErrorPanel from "../../components/ErrorPanel.jsx";
import LoadingState from "../../components/LoadingState.jsx";
import PageHeader from "../../components/PageHeader.jsx";
import StatCard from "../../components/StatCard.jsx";
import { useApiResource } from "../../hooks/useApiResource.js";
import useDocumentTitle from "../../hooks/useDocumentTitle.js";
import { fetchAdminDashboard } from "../../services/admin.js";

const tiles = [
  { key: "customer_count", label: "Customers", note: "Count from Flask" },
  { key: "transaction_count", label: "Transactions", note: "Count from Flask" },
  { key: "security_log_count", label: "Security-log events", note: "IDS and audit combined" },
];

export default function AdminDashboardPage() {
  useDocumentTitle("Administrator dashboard");
  const load = useCallback(() => fetchAdminDashboard(), []);
  const { data: summary, error, loading, retry } = useApiResource(load);

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="Administrator"
        title="Dashboard"
        description="Operational totals come from administrator-only Flask routes. Figures are not mocked."
      >
        <div className="flex flex-wrap gap-2">
          <Link to="/admin/customers" className="btn btn-primary btn-sm">
            Customers
          </Link>
          <Link to="/admin/activity" className="btn btn-outline btn-sm">
            Security activity
          </Link>
        </div>
      </PageHeader>
      {error ? <ErrorPanel message={error} onRetry={retry} /> : null}
      {loading ? <LoadingState label="Loading administrator summary" /> : null}
      {!loading && summary ? (
        <>
          <div className="grid gap-4 sm:grid-cols-3">
            {tiles.map((tile) => (
              <StatCard key={tile.key} label={tile.label} value={summary[tile.key]} note={tile.note} />
            ))}
          </div>
          <AppCard title="Read-only administration" description="This prototype does not add customer editing, password resets, or administrator creation.">
            <p className="text-sm leading-relaxed text-base-content/70">
              Password hashes and cryptographic keys are not included in this summary. Use Customers for the
              directory and Security activity for IDS alerts versus audit events.
            </p>
          </AppCard>
        </>
      ) : null}
    </div>
  );
}
