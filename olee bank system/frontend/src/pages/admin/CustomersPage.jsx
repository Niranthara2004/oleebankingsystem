import { useCallback } from "react";
import AppAlert from "../../components/AppAlert.jsx";
import DataTable from "../../components/DataTable.jsx";
import EmptyState from "../../components/EmptyState.jsx";
import ErrorPanel from "../../components/ErrorPanel.jsx";
import LoadingState from "../../components/LoadingState.jsx";
import PageHeader from "../../components/PageHeader.jsx";
import { useApiResource } from "../../hooks/useApiResource.js";
import useDocumentTitle from "../../hooks/useDocumentTitle.js";
import { fetchAdminCustomers } from "../../services/admin.js";
import { AccountStatus } from "../../utils/display.jsx";

export default function CustomersPage() {
  useDocumentTitle("Customer management");
  const load = useCallback(() => fetchAdminCustomers(), []);
  const { data, error, loading, retry } = useApiResource(load);
  const customers = data?.customers ?? [];

  return (
    <div className="space-y-4">
      <PageHeader
        eyebrow="Administrator"
        title="Customer directory"
        description="Identifier, email, and account status only. This view is read-only."
      />
      <AppAlert>No edit, delete, password, or role actions are available. Flask does not expose those operations.</AppAlert>
      {error ? <ErrorPanel message={error} onRetry={retry} /> : null}
      {loading ? <LoadingState label="Loading customers" /> : null}
      {!loading && !error ? (
        customers.length ? (
          <>
            <ul className="grid gap-3 md:hidden">
              {customers.map((customer) => (
                <li key={customer.id} className="rounded-xl border border-base-300 bg-base-100 p-4 shadow-sm">
                  <p className="text-xs font-semibold uppercase tracking-wide text-base-content/55">Customer ID</p>
                  <p className="mt-1 font-medium">{customer.id}</p>
                  <p className="mt-2 break-all text-sm">{customer.email}</p>
                  <div className="mt-3">
                    <AccountStatus status={customer.status} />
                  </div>
                </li>
              ))}
            </ul>
            <div className="hidden md:block">
              <DataTable
                caption="Registered customers"
                columns={["ID", "Email", "Account status"]}
                emptyMessage="No customers found. Hashes, passwords, and session cookies are never shown here."
                rows={customers.map((customer) => ({
                  key: String(customer.id),
                  cells: [customer.id, customer.email, <AccountStatus status={customer.status} />],
                }))}
              />
            </div>
          </>
        ) : (
          <EmptyState
            title="No customers found"
            description="Hashes, passwords, and session cookies are never shown here."
          />
        )
      ) : null}
    </div>
  );
}
