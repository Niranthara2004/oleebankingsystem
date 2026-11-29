import { useCallback } from "react";
import { Link } from "react-router-dom";
import AppCard from "../../components/AppCard.jsx";
import DataTable from "../../components/DataTable.jsx";
import EmptyState from "../../components/EmptyState.jsx";
import ErrorPanel from "../../components/ErrorPanel.jsx";
import LoadingState from "../../components/LoadingState.jsx";
import PageHeader from "../../components/PageHeader.jsx";
import StatCard from "../../components/StatCard.jsx";
import { useApiResource } from "../../hooks/useApiResource.js";
import useDocumentTitle from "../../hooks/useDocumentTitle.js";
import { fetchCustomerDashboard } from "../../services/customer.js";
import { AccountStatus, AmountCell, formatPaymentType, formatTimestamp } from "../../utils/display.jsx";

const quickActions = [
  { to: "/customer/transfers", label: "Transfer money", variant: "btn btn-primary btn-sm" },
  { to: "/customer/bills", label: "Pay a bill", variant: "btn btn-outline btn-sm" },
  { to: "/customer/accounts", label: "View accounts", variant: "btn btn-ghost btn-sm" },
  { to: "/customer/transactions", label: "View transaction history", variant: "btn btn-ghost btn-sm" },
];

export default function CustomerDashboardPage() {
  useDocumentTitle("Customer dashboard");
  const load = useCallback(() => fetchCustomerDashboard(), []);
  const { data, error, loading, retry } = useApiResource(load);

  const accounts = data?.accounts ?? [];
  const recent = data?.recent_transactions ?? [];
  const summary = data?.summary;
  const name = data?.customer?.full_name;

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="Customer"
        title={name ? `Welcome, ${name}` : "Dashboard"}
        description="Figures below are returned by Flask for this signed-in customer only."
      >
        <div className="flex flex-wrap gap-2">
          {quickActions.map((action) => (
            <Link key={action.to} to={action.to} className={action.variant}>
              {action.label}
            </Link>
          ))}
        </div>
      </PageHeader>

      {error ? <ErrorPanel message={error} onRetry={retry} /> : null}
      {loading ? <LoadingState label="Loading your accounts" /> : null}

      {!loading && data ? (
        <>
          <div className="grid gap-4 sm:grid-cols-2">
            <StatCard
              label="Total balance"
              value={summary?.total_balance ?? "0.00"}
              note="Total calculated by Flask, not the browser"
            />
            <StatCard
              label="Owned accounts"
              value={summary?.account_count ?? 0}
              note="Count from Flask"
            />
          </div>

          <AppCard title="Your accounts" description="Only accounts owned by this customer are listed.">
            {accounts.length ? (
              <ul className="divide-y divide-base-200">
                {accounts.map((account) => (
                  <li
                    key={account.account_number}
                    className="flex flex-wrap items-center justify-between gap-3 py-3 first:pt-0 last:pb-0"
                  >
                    <span>
                      <span className="block font-medium">{account.account_number}</span>
                      <span className="text-xs capitalize text-base-content/60">{account.account_type}</span>
                    </span>
                    <span className="flex items-center gap-3">
                      <span className="font-semibold tabular-nums">{account.balance}</span>
                      <AccountStatus status={account.status} />
                    </span>
                  </li>
                ))}
              </ul>
            ) : (
              <EmptyState
                title="No accounts yet"
                description="When the bank assigns an account, it will appear here. Nothing is generated in the browser."
              />
            )}
          </AppCard>

          <AppCard title="Recent transactions" description="Latest activity returned by Flask for your accounts.">
            {recent.length ? (
              <>
                <DataTable
                  caption="Recent transactions"
                  columns={["Date", "Type", "Reference", "Amount", "Status"]}
                  emptyMessage="No recent transactions. Completed transfers and bill payments will appear here."
                  rows={recent.map((item) => ({
                    key: item.reference,
                    cells: [
                      formatTimestamp(item.created_at),
                      formatPaymentType(item.type),
                      item.reference,
                      <AmountCell amount={item.amount} type={item.type} />,
                      item.status,
                    ],
                  }))}
                />
                <p className="mt-4">
                  <Link to="/customer/transactions" className="link link-primary text-sm">
                    View full history
                  </Link>
                </p>
              </>
            ) : (
              <EmptyState
                title="No recent transactions"
                description="Completed transfers and bill payments will appear here after Flask records them."
              />
            )}
          </AppCard>
        </>
      ) : null}
    </div>
  );
}
