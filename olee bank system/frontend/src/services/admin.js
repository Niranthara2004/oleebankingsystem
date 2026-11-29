import { apiRequest } from "./http.js";

export function fetchAdminDashboard() {
  return apiRequest("/api/admin/dashboard");
}

export function fetchAdminCustomers() {
  return apiRequest("/api/admin/customers");
}

export function fetchAdminActivity() {
  return apiRequest("/api/admin/activity");
}
