import { apiRequest } from "./http.js";

export function fetchCustomerDashboard() {
  return apiRequest("/api/customer/dashboard");
}

export function fetchCustomerAccounts() {
  return apiRequest("/api/customer/accounts");
}

export function fetchTransferForm() {
  return apiRequest("/api/customer/transfers");
}

export function submitTransfer(fields) {
  return apiRequest("/api/customer/transfers", {
    method: "POST",
    form: {
      form_token: fields.form_token,
      sender_account_number: fields.sender_account_number,
      receiver_account_number: fields.receiver_account_number,
      amount: fields.amount,
      payment_reference: fields.payment_reference,
    },
  });
}

export function fetchBillForm() {
  return apiRequest("/api/customer/bills");
}

export function submitBillPayment(fields) {
  return apiRequest("/api/customer/bills", {
    method: "POST",
    form: {
      form_token: fields.form_token,
      sender_account_number: fields.sender_account_number,
      payee_account_number: fields.payee_account_number,
      bill_reference: fields.bill_reference,
      amount: fields.amount,
    },
  });
}

export function fetchCustomerTransactions() {
  return apiRequest("/api/customer/transactions");
}
