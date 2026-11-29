export default function SecurityIndicator({ inverted = false }) {
  return (
    <p
      className={`inline-flex items-center gap-2 rounded-full border px-3 py-1 text-xs font-medium ${
        inverted
          ? "border-white/20 bg-white/10 text-neutral-content"
          : "border-base-300 bg-base-100 text-base-content/80"
      }`}
    >
      <span className="inline-block h-2 w-2 rounded-full bg-success" aria-hidden="true" />
      HTTPS session — credentials stay on the server
    </p>
  );
}
