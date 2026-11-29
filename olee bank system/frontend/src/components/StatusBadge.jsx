const severityClass = {
  info: "badge badge-info badge-outline",
  warning: "badge badge-warning badge-outline",
  critical: "badge badge-error",
};

export default function StatusBadge({ severity }) {
  const label = severity === "critical" ? "critical" : severity === "warning" ? "warning" : "info";
  return <span className={`${severityClass[label]} font-medium capitalize`}>{label}</span>;
}
