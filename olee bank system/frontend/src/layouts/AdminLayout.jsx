import AppShell from "./AppShell.jsx";

const links = [
  { to: "/admin/dashboard", label: "Dashboard" },
  { to: "/admin/customers", label: "Customers" },
  { to: "/admin/activity", label: "Security activity" },
];

export default function AdminLayout() {
  return <AppShell area="Administration" navLabel="Administrator" drawerId="admin-nav" links={links} />;
}
