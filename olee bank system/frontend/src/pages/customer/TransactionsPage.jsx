import { useCallback } from "react";
import DataTable from "../../components/DataTable.jsx";
import EmptyState from "../../components/EmptyState.jsx";
import ErrorPanel from "../../components/ErrorPanel.jsx";
import LoadingState from "../../components/LoadingState.jsx";
import PageHeader from "../../components/PageHeader.jsx";
import { useApiResource } from "../../hooks/useApiResource.js";
import useDocumentTitle from "../../hooks/useDocumentTitle.js";
import { fetchCustomerTransactions } from "../../services/customer.js";
import { AmountCell, PaymentStatus, formatPaymentType, formatTimestamp } from "../../utils/display.jsx";

export default function TransactionsPage() {
  useDocumentTitle("Transaction history");
  const load = useCallback(() => fetchCustomerTransactions(), []);
  const { data, error, loading, retry } = useApiResource(load);
  const transactions = data?.transactions ?? [];

  return (
    <div className="space-y-4">
      <PageHeader
        eyebrow="Customer"
        title="Transaction history"
        description="Flask decrypts payment details for your accounts only. Ciphertext and signatures are not shown."
      />
      {error ? <ErrorPanel message={error} onRetry={retry} /> : null}
      {loading ? <LoadingState label="Loading transactions" /> : null}
      {!loading && !error ? (
        transactions.length ? (
          <>
            <ul className="grid gap-3 lg:hidden">
              {transactions.map((item) => (
                <li key={item.reference} className="rounded-xl border border-base-300 bg-base-100 p-4 shadow-sm">
                  <div className="flex items-start justify-between gap-3">
                    <div>
                      <p className="text-xs text-base-content/55">{formatTimestamp(item.created_at)}</p>
                      <p className="mt-1 font-medium">{formatPaymentType(item.type)}</p>
                      <p className="mt-1 text-xs break-all text-base-content/65">{item.reference}</p>
                    </div>
                    <AmountCell amount={item.amount} type={item.type} />
                  </div>
                  <p className="mt-3 text-sm leading-relaxed text-base-content/75">{item.description || "—"}</p>
                  <dl className="mt-3 grid grid-cols-2 gap-2 text-xs text-base-content/70">
                    <div>
                      <dt className="font-semibold uppercase tracking-wide">From</dt>
                      <dd>{item.sender_account_number}</dd>
                    </div>
                    <div>
                      <dt className="font-semibold uppercase tracking-wide">To</dt>
                      <dd>{item.receiver_account_number}</dd>
                    </div>
                  </dl>
                  <div className="mt-3">
                    <PaymentStatus status={item.status} />
                  </div>
                </li>
              ))}
            </ul>
            <div className="hidden lg:block">
              <DataTable
                caption="Customer transactions"
                columns={["Date", "Type", "Reference", "Payment detail", "From", "To", "Amount", "Status"]}
                emptyMessage="No transactions yet. History appears here after a successful transfer or bill payment."
                rows={transactions.map((item) => ({
                  key: item.reference,
                  cells: [
                    formatTimestamp(item.created_at),
                    formatPaymentType(item.type),
                    item.reference,
                    item.description || "—",
                    item.sender_account_number,
                    item.receiver_account_number,
                    <AmountCell amount={item.amount} type={item.type} />,
                    <PaymentStatus status={item.status} />,
                  ],
                }))}
              />
            </div>
          </>
        ) : (
          <EmptyState
            title="No transactions yet"
            description="History appears here after Flask records a successful transfer or bill payment."
          />
        )
      ) : null}
    </div>
  );
}
