export default function AppAlert({ tone = "info", children }) {
  const cls =
    tone === "error"
      ? "alert alert-error"
      : tone === "warning"
        ? "alert alert-warning"
        : tone === "success"
          ? "alert alert-success"
          : "alert alert-info";
  return (
    <div className={`${cls} text-sm`} role={tone === "error" ? "alert" : "status"}>
      <span>{children}</span>
    </div>
  );
}
