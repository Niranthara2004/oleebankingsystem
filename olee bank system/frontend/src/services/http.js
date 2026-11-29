export class ApiError extends Error {
  constructor(message, status, errors = [], category = "") {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.errors = errors;
    this.category = category;
  }
}

function readErrorMessage(payload, fallback) {
  if (payload && typeof payload.error === "string" && payload.error) {
    return payload.error;
  }
  if (payload && Array.isArray(payload.errors) && payload.errors[0]) {
    return payload.errors[0];
  }
  return fallback;
}

export function navigateForApiError(error, navigate, setUser) {
  if (!(error instanceof ApiError)) {
    return false;
  }
  if (error.status === 401) {
    setUser?.(null);
    navigate("/login", { replace: true, state: { notice: "Please log in to continue." } });
    return true;
  }
  if (error.status === 403) {
    navigate("/403", { replace: true });
    return true;
  }
  return false;
}

export async function apiRequest(path, { method = "GET", form } = {}) {
  const headers = { Accept: "application/json" };
  const options = {
    method,
    credentials: "same-origin",
    headers,
  };

  if (form) {
    headers["Content-Type"] = "application/x-www-form-urlencoded";
    options.body = new URLSearchParams(form).toString();
  }

  let response;
  try {
    response = await fetch(path, options);
  } catch {
    throw new ApiError("The service is temporarily unavailable.", 0);
  }

  let payload = {};
  const contentType = response.headers.get("content-type") || "";
  if (contentType.includes("application/json")) {
    try {
      payload = await response.json();
    } catch {
      payload = {};
    }
  }

  if (!response.ok) {
    throw new ApiError(
      readErrorMessage(payload, "The request could not be completed."),
      response.status,
      Array.isArray(payload.errors) ? payload.errors : [],
      typeof payload.category === "string" ? payload.category : "",
    );
  }

  return payload;
}
