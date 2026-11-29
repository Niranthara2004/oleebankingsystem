import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { SessionProvider } from "../hooks/useSession.jsx";
import AdminLayout from "../layouts/AdminLayout.jsx";
import CustomerLayout from "../layouts/CustomerLayout.jsx";
import PublicLayout from "../layouts/PublicLayout.jsx";
import ActivityPage from "../pages/admin/ActivityPage.jsx";
import AdminDashboardPage from "../pages/admin/DashboardPage.jsx";
import CustomersPage from "../pages/admin/CustomersPage.jsx";
import AccountsPage from "../pages/customer/AccountsPage.jsx";
import BillsPage from "../pages/customer/BillsPage.jsx";
import CustomerDashboardPage from "../pages/customer/DashboardPage.jsx";
import TransactionsPage from "../pages/customer/TransactionsPage.jsx";
import TransferPage from "../pages/customer/TransferPage.jsx";
import ForbiddenPage from "../pages/public/ForbiddenPage.jsx";
import HomePage from "../pages/public/HomePage.jsx";
import LoginPage from "../pages/public/LoginPage.jsx";
import NotFoundPage from "../pages/public/NotFoundPage.jsx";
import RegisterPage from "../pages/public/RegisterPage.jsx";

export default function AppRouter() {
  return (
    <BrowserRouter>
      <SessionProvider>
        <Routes>
          <Route element={<PublicLayout />}>
            <Route path="/" element={<HomePage />} />
            <Route path="/login" element={<LoginPage />} />
            <Route path="/register" element={<RegisterPage />} />
            <Route path="/403" element={<ForbiddenPage />} />
            <Route path="*" element={<NotFoundPage />} />
          </Route>
          <Route path="/customer" element={<CustomerLayout />}>
            <Route index element={<Navigate to="dashboard" replace />} />
            <Route path="dashboard" element={<CustomerDashboardPage />} />
            <Route path="accounts" element={<AccountsPage />} />
            <Route path="transfers" element={<TransferPage />} />
            <Route path="transfer" element={<TransferPage />} />
            <Route path="bills" element={<BillsPage />} />
            <Route path="transactions" element={<TransactionsPage />} />
            <Route path="*" element={<NotFoundPage />} />
          </Route>
          <Route path="/admin" element={<AdminLayout />}>
            <Route index element={<Navigate to="dashboard" replace />} />
            <Route path="dashboard" element={<AdminDashboardPage />} />
            <Route path="customers" element={<CustomersPage />} />
            <Route path="activity" element={<ActivityPage />} />
            <Route path="*" element={<NotFoundPage />} />
          </Route>
        </Routes>
      </SessionProvider>
    </BrowserRouter>
  );
}
