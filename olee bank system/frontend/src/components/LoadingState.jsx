export default function LoadingState({ label = "Waiting for the Flask API" }) {
  return (
    <div
      className="flex items-center gap-3 rounded-xl border border-dashed border-base-300 bg-base-100 px-4 py-6 text-sm text-base-content/70"
      role="status"
      aria-live="polite"
      aria-busy="true"
    >
      <span className="loading loading-spinner loading-sm text-primary" aria-hidden="true" />
      <span>{label}</span>
    </div>
  );
}
