export default function StatCard({ label, value, note }) {
  return (
    <section className="rounded-xl border border-base-300 bg-base-100 p-5 shadow-sm">
      <p className="text-xs font-semibold uppercase tracking-wide text-base-content/55">{label}</p>
      <p className="mt-2 text-2xl font-semibold tracking-tight tabular-nums text-primary">{value}</p>
      {note ? <p className="mt-1 text-xs leading-relaxed text-base-content/60">{note}</p> : null}
    </section>
  );
}
