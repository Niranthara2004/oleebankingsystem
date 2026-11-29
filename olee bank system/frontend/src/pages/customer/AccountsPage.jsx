import { useCallback } from "react";
import EmptyState from "../../components/EmptyState.jsx";
import ErrorPanel from "../../components/ErrorPanel.jsx";
import LoadingState from "../../components/LoadingState.jsx";
import PageHeader from "../../components/PageHeader.jsx";
import { useApiResource } from "../../hooks/useApiResource.js";
import useDocumentTitle from "../../hooks/useDocumentTitle.js";
import { fetchCustomerAccounts } from "../../services/customer.js";
import { AccountStatus } from "../../utils/display.jsx";
import DataTable from "../../components/DataTable.jsx";

export default function AccountsPage() {
  useDocumentTitle("Accounts");
  const load = useCallback(() => fetchCustomerAccounts(), []);
  const { data, error, loading, retry } = useApiResource(load);
  const accounts = data?.accounts ?? [];

  return (
    <div className="space-y-4">
      <PageHeader
        eyebrow="Customer"
        title="My accounts"
        description="Flask returns only accounts owned by the signed-in customer."
      />
      {error ? <ErrorPanel message={error} onRetry={retry} /> : null}
      {loading ? <LoadingState label="Loading accounts" /> : null}
      {!loading && !error ? (
        accounts.length ? (
          <DataTable
            caption="Customer accounts"
            columns={["Account number", "Type", "Balance", "Status"]}
            emptyMessage="No accounts are currently assigned to you."
            rows={accounts.map((account) => ({
              key: account.account_number,
              cells: [
                account.account_number,
                <span className="capitalize">{account.account_type}</span>,
                <span className="font-semibold tabular-nums">{account.balance}</span>,
                <AccountStatus status={account.status} />,
              ],
            }))}
          />
        ) : (
          <EmptyState
            title="No accounts assigned"
            description="This workspace does not open accounts. When the bank assigns one, it will appear here with the number, balance, and status returned by Flask."
          />
        )
      ) : null}
    </div>
  );
}
