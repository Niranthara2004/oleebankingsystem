import { PaymentStatus } from "../utils/display.jsx";
import AppAlert from "./AppAlert.jsx";

export default function PaymentReceipt({ title, message, transaction }) {
  if (!message && !transaction) {
    return null;
  }

  return (
    <div className="space-y-3" role="status" aria-live="polite">
      {message ? <AppAlert tone="success">{message}</AppAlert> : null}
      {transaction ? (
        <dl className="grid gap-3 rounded-xl border border-success/30 bg-success/5 p-4 text-sm sm:grid-cols-2">
          <div>
            <dt className="text-xs font-semibold uppercase tracking-wide text-base-content/55">{title}</dt>
            <dd className="mt-1 font-medium">{transaction.reference}</dd>
          </div>
          <div>
            <dt className="text-xs font-semibold uppercase tracking-wide text-base-content/55">Amount</dt>
            <dd className="mt-1 font-semibold tabular-nums">{transaction.amount}</dd>
          </div>
          <div>
            <dt className="text-xs font-semibold uppercase tracking-wide text-base-content/55">From</dt>
            <dd className="mt-1">{transaction.sender_account_number}</dd>
          </div>
          <div>
            <dt className="text-xs font-semibold uppercase tracking-wide text-base-content/55">To</dt>
            <dd className="mt-1">{transaction.receiver_account_number}</dd>
          </div>
          <div>
            <dt className="text-xs font-semibold uppercase tracking-wide text-base-content/55">Status</dt>
            <dd className="mt-1">
              <PaymentStatus status={transaction.status} />
            </dd>
          </div>
        </dl>
      ) : null}
    </div>
  );
}
