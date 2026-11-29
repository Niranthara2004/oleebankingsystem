export function formatTimestamp(value) {
  if (!value) {
    return "—";
  }
  const parsed = new Date(value);
  if (Number.isNaN(parsed.getTime())) {
    return value;
  }
  return parsed.toLocaleString();
}

export function formatPaymentType(type) {
  if (type === "bill_payment") {
    return "Bill payment";
  }
  if (type === "incoming") {
    return "Incoming";
  }
  return "Transfer";
}

export function AccountStatus({ status }) {
  const active = status === "active";
  return (
    <span className={active ? "badge badge-success badge-outline capitalize" : "badge badge-ghost capitalize"}>
      {status || "unknown"}
    </span>
  );
}

export function PaymentStatus({ status }) {
  const completed = status === "completed";
  return (
    <span className={`${completed ? "badge badge-success badge-outline" : "badge badge-outline"} capitalize`}>
      {status}
    </span>
  );
}

export function AmountCell({ amount, type }) {
  const incoming = type === "incoming";
  return <span className={`olee-amount ${incoming ? "olee-amount-in" : "olee-amount-out"}`}>{amount}</span>;
}

export function amountPreview(value) {
  const trimmed = String(value ?? "").trim();
  if (!/^\d+(\.\d{1,2})?$/.test(trimmed)) {
    return "";
  }
  const [whole, fraction = ""] = trimmed.split(".");
  return `${whole}.${fraction.padEnd(2, "0")}`;
}
