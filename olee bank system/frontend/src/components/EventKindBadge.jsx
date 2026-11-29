export default function EventKindBadge({ kind }) {
  if (kind === "ids") {
    return <span className="badge badge-error badge-outline font-medium">IDS alert</span>;
  }
  return <span className="badge badge-ghost font-medium">Audit event</span>;
}
