import { apiRequest } from "./http.js";

export function registerCustomer(fields) {
  return apiRequest("/api/auth/register", {
    method: "POST",
    form: {
      full_name: fields.full_name,
      email: fields.email,
      password: fields.password,
      confirm_password: fields.confirm_password,
    },
  });
}

export function loginWithPassword(email, password) {
  return apiRequest("/api/auth/login", {
    method: "POST",
    form: { email, password },
  });
}

export function logoutSession() {
  return apiRequest("/api/auth/logout", { method: "POST" });
}

export function readSession() {
  return apiRequest("/api/session");
}
