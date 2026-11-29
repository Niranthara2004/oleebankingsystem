export default function EmptyState({ title, description }) {
  return (
    <div className="rounded-xl border border-dashed border-base-300 bg-base-100 px-5 py-10 text-center">
      <p className="text-sm font-semibold text-base-content">{title}</p>
      <p className="mx-auto mt-2 max-w-md text-sm leading-relaxed text-base-content/65">{description}</p>
    </div>
  );
}
