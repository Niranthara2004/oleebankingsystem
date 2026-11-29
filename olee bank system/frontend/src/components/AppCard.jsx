export default function AppCard({ title, description, children, footer, className = "" }) {
  return (
    <section className={`rounded-xl border border-base-300 bg-base-100 shadow-sm ${className}`}>
      {(title || description) && (
        <div className="border-b border-base-200 px-5 py-4">
          {title ? <h2 className="text-base font-semibold text-base-content">{title}</h2> : null}
          {description ? <p className="mt-1 text-sm text-base-content/70">{description}</p> : null}
        </div>
      )}
      <div className="px-5 py-5">{children}</div>
      {footer ? <div className="border-t border-base-200 px-5 py-3">{footer}</div> : null}
    </section>
  );
}
