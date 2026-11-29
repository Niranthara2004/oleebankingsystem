export default function AppFooter() {
  return (
    <footer className="mt-auto border-t border-base-300 bg-base-100">
      <div className="mx-auto flex max-w-6xl flex-col gap-1 px-4 py-5 text-xs text-base-content/60 sm:flex-row sm:items-center sm:justify-between">
        <p>Olee SecureBank — local university cybersecurity prototype.</p>
        <p>Authentication, RBAC, encryption, and audit remain on Flask.</p>
      </div>
    </footer>
  );
}
