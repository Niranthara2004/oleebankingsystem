export default function PageHeader({ eyebrow, title, description, children }) {
  return (
    <header className="mb-6 space-y-2">
      {eyebrow ? <p className="text-xs font-semibold uppercase tracking-wide text-primary">{eyebrow}</p> : null}
      <div className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
        <div className="min-w-0 space-y-1">
          <h1 className="text-2xl font-semibold tracking-tight text-base-content">{title}</h1>
          {description ? <p className="max-w-2xl text-sm leading-relaxed text-base-content/70">{description}</p> : null}
        </div>
        {children ? <div className="shrink-0">{children}</div> : null}
      </div>
    </header>
  );
}
