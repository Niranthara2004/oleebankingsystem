import { useCallback, useEffect, useState } from "react";
import AppAlert from "../../components/AppAlert.jsx";
import AppButton from "../../components/AppButton.jsx";
import AppCard from "../../components/AppCard.jsx";
import EmptyState from "../../components/EmptyState.jsx";
import ErrorPanel from "../../components/ErrorPanel.jsx";
import FormField from "../../components/FormField.jsx";
import LoadingState from "../../components/LoadingState.jsx";
import PageHeader from "../../components/PageHeader.jsx";
import PaymentReceipt from "../../components/PaymentReceipt.jsx";
import { useApiGuard, safeErrorMessage } from "../../hooks/useApiGuard.js";
import useDocumentTitle from "../../hooks/useDocumentTitle.js";
import { ApiError } from "../../services/http.js";
import { fetchBillForm, submitBillPayment } from "../../services/customer.js";
import { amountPreview } from "../../utils/display.jsx";

const emptyForm = {
  sender_account_number: "",
  payee_account_number: "",
  bill_reference: "",
  amount: "",
};

export default function BillsPage() {
  useDocumentTitle("Bill payment");
  const guard = useApiGuard();
  const [accounts, setAccounts] = useState([]);
  const [formToken, setFormToken] = useState("");
  const [fields, setFields] = useState(emptyForm);
  const [loadError, setLoadError] = useState("");
  const [error, setError] = useState("");
  const [warning, setWarning] = useState("");
  const [receipt, setReceipt] = useState(null);
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);

  const loadForm = useCallback(async () => {
    const payload = await fetchBillForm();
    const nextAccounts = payload.accounts ?? [];
    setAccounts(nextAccounts);
    setFormToken(payload.form_token || "");
    setFields((current) => ({
      ...current,
      sender_account_number:
        current.sender_account_number &&
        nextAccounts.some((account) => account.account_number === current.sender_account_number)
          ? current.sender_account_number
          : nextAccounts[0]?.account_number || "",
    }));
  }, []);

  useEffect(() => {
    let cancelled = false;
    async function load() {
      setLoading(true);
      setLoadError("");
      try {
        await loadForm();
      } catch (caught) {
        if (!cancelled && !guard(caught)) {
          setLoadError(safeErrorMessage(caught));
        }
      } finally {
        if (!cancelled) {
          setLoading(false);
        }
      }
    }
    load();
    return () => {
      cancelled = true;
    };
  }, [guard, loadForm]);

  function updateField(name, value) {
    setFields((current) => ({ ...current, [name]: value }));
  }

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");
    setWarning("");
    setReceipt(null);
    setSubmitting(true);
    try {
      const payload = await submitBillPayment({ ...fields, form_token: formToken });
      setReceipt(payload);
      setFields((current) => ({
        ...current,
        payee_account_number: "",
        bill_reference: "",
        amount: "",
      }));
      await loadForm();
    } catch (caught) {
      if (!guard(caught)) {
        const message = safeErrorMessage(caught);
        if (caught instanceof ApiError && caught.category === "expired_form_token") {
          setWarning(message);
        } else {
          setError(message);
        }
        try {
          await loadForm();
        } catch (reloadError) {
          guard(reloadError);
        }
      }
    } finally {
      setSubmitting(false);
    }
  }

  async function retryLoad() {
    setLoading(true);
    setLoadError("");
    try {
      await loadForm();
    } catch (caught) {
      if (!guard(caught)) {
        setLoadError(safeErrorMessage(caught));
      }
    } finally {
      setLoading(false);
    }
  }

  const disabled = loading || submitting || !accounts.length || !formToken;
  const preview = amountPreview(fields.amount);

  return (
    <div className="space-y-4">
      <PageHeader
        eyebrow="Customer"
        title="Pay a bill"
        description="Bill payments use the same protected transaction service as transfers."
      />
      {loading ? <LoadingState label="Loading bill payment form" /> : null}
      {loadError && !loading ? <ErrorPanel message={loadError} onRetry={retryLoad} /> : null}
      {!loading && !accounts.length && !loadError ? (
        <EmptyState
          title="No active payer account"
          description="A bill can be paid only after Flask lists an active account for this customer."
        />
      ) : null}
      <AppCard title="Bill payment" description="Payer accounts and the one-time form token come from Flask.">
        <form className="grid gap-4 md:grid-cols-2" onSubmit={handleSubmit} noValidate>
          <input type="hidden" name="form_token" value={formToken} />
          <FormField id="bill-from" label="Payer account">
            <select
              id="bill-from"
              name="sender_account_number"
              className="select select-bordered w-full"
              value={fields.sender_account_number}
              onChange={(event) => updateField("sender_account_number", event.target.value)}
              disabled={disabled}
              required
            >
              {!accounts.length ? <option value="">No active account available</option> : null}
              {accounts.map((account) => (
                <option key={account.account_number} value={account.account_number}>
                  {account.account_number} — {account.balance}
                </option>
              ))}
            </select>
          </FormField>
          <FormField id="bill-payee" label="Payee account number">
            <input
              id="bill-payee"
              name="payee_account_number"
              className="input input-bordered w-full"
              maxLength={20}
              value={fields.payee_account_number}
              onChange={(event) => updateField("payee_account_number", event.target.value)}
              disabled={disabled}
              required
            />
          </FormField>
          <FormField id="bill-reference" label="Bill / payee reference" hint="Required. Validated on the server.">
            <input
              id="bill-reference"
              name="bill_reference"
              className="input input-bordered w-full"
              maxLength={86}
              value={fields.bill_reference}
              onChange={(event) => updateField("bill_reference", event.target.value)}
              disabled={disabled}
              required
            />
          </FormField>
          <FormField
            id="bill-amount"
            label="Amount"
            hint={preview ? `Amount as entered: ${preview}` : "Positive amount with up to two decimal places."}
          >
            <input
              id="bill-amount"
              name="amount"
              className="input input-bordered w-full"
              inputMode="decimal"
              value={fields.amount}
              onChange={(event) => updateField("amount", event.target.value)}
              disabled={disabled}
              required
            />
          </FormField>
          <div className="md:col-span-2 space-y-3">
            <AppAlert>Descriptions are encrypted after Flask accepts the payment. Signatures stay on the server.</AppAlert>
            <PaymentReceipt title="Payment reference" message={receipt?.message} transaction={receipt?.transaction} />
            {warning ? <AppAlert tone="warning">{warning} A new form token has been requested.</AppAlert> : null}
            {error ? <AppAlert tone="error">{error}</AppAlert> : null}
            <AppButton type="submit" disabled={disabled}>
              {submitting ? "Paying…" : "Pay bill"}
            </AppButton>
          </div>
        </form>
      </AppCard>
    </div>
  );
}
