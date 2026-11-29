import AppShell from "./AppShell.jsx";

const links = [
  { to: "/customer/dashboard", label: "Dashboard" },
  { to: "/customer/accounts", label: "Accounts" },
  { to: "/customer/transfers", label: "Transfer" },
  { to: "/customer/bills", label: "Pay bills" },
  { to: "/customer/transactions", label: "Transactions" },
];

export default function CustomerLayout() {
  return <AppShell area="Customer banking" navLabel="Customer" drawerId="customer-nav" links={links} />;
}
