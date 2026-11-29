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
import { fetchTransferForm, submitTransfer } from "../../services/customer.js";
import { amountPreview } from "../../utils/display.jsx";

const emptyForm = {
  sender_account_number: "",
  receiver_account_number: "",
  amount: "",
  payment_reference: "",
};

export default function TransferPage() {
  useDocumentTitle("Transfer");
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
    const payload = await fetchTransferForm();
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
      const payload = await submitTransfer({ ...fields, form_token: formToken });
      setReceipt(payload);
      setFields((current) => ({
        ...current,
        receiver_account_number: "",
        amount: "",
        payment_reference: "",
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
        title="Transfer money"
        description="Payments use Flask form tokens and process_account_payment(). The browser does not move money."
      />
      {loading ? <LoadingState label="Loading transfer form" /> : null}
      {loadError && !loading ? <ErrorPanel message={loadError} onRetry={retryLoad} /> : null}
      {!loading && !accounts.length && !loadError ? (
        <EmptyState
          title="No active sender account"
          description="A transfer can be submitted only after Flask lists an active account for this customer."
        />
      ) : null}
      <AppCard title="New transfer" description="Sender accounts and the one-time form token come from Flask.">
        <form className="grid gap-4 md:grid-cols-2" onSubmit={handleSubmit} noValidate>
          <input type="hidden" name="form_token" value={formToken} />
          <FormField id="transfer-from" label="From account" hint="Only your active accounts are listed.">
            <select
              id="transfer-from"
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
          <FormField id="transfer-to" label="Receiver account number" hint="Use the payee’s account number.">
            <input
              id="transfer-to"
              name="receiver_account_number"
              className="input input-bordered w-full"
              maxLength={20}
              value={fields.receiver_account_number}
              onChange={(event) => updateField("receiver_account_number", event.target.value)}
              disabled={disabled}
              required
            />
          </FormField>
          <FormField
            id="transfer-amount"
            label="Amount"
            hint={preview ? `Amount as entered: ${preview}` : "Positive amount with up to two decimal places."}
          >
            <input
              id="transfer-amount"
              name="amount"
              className="input input-bordered w-full"
              inputMode="decimal"
              value={fields.amount}
              onChange={(event) => updateField("amount", event.target.value)}
              disabled={disabled}
              required
            />
          </FormField>
          <FormField id="transfer-reference" label="Payment reference" hint="Letters, numbers, and basic punctuation only.">
            <input
              id="transfer-reference"
              name="payment_reference"
              className="input input-bordered w-full"
              maxLength={100}
              value={fields.payment_reference}
              onChange={(event) => updateField("payment_reference", event.target.value)}
              disabled={disabled}
              required
            />
          </FormField>
          <div className="md:col-span-2 space-y-3">
            <AppAlert>
              Replay protection, insufficient-funds checks, AES-GCM, and RSA signing stay on the server.
            </AppAlert>
            <PaymentReceipt title="Transfer reference" message={receipt?.message} transaction={receipt?.transaction} />
            {warning ? <AppAlert tone="warning">{warning} A new form token has been requested.</AppAlert> : null}
            {error ? <AppAlert tone="error">{error}</AppAlert> : null}
            <AppButton type="submit" disabled={disabled}>
              {submitting ? "Sending…" : "Complete transfer"}
            </AppButton>
          </div>
        </form>
      </AppCard>
    </div>
  );
}
