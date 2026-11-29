import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import AppAlert from "../../components/AppAlert.jsx";
import AppButton from "../../components/AppButton.jsx";
import AppCard from "../../components/AppCard.jsx";
import FormField from "../../components/FormField.jsx";
import PasswordInput from "../../components/PasswordInput.jsx";
import SecurityIndicator from "../../components/SecurityIndicator.jsx";
import useDocumentTitle from "../../hooks/useDocumentTitle.js";
import { ApiError } from "../../services/http.js";
import { registerCustomer } from "../../services/auth.js";

const fieldErrorMatchers = [
  ["full_name", "Full name"],
  ["email", "Email"],
  ["password", "Password confirmation"],
  ["password", "Password"],
];

function errorsByField(messages) {
  const mapped = { full_name: "", email: "", password: "", confirm_password: "" };
  for (const message of messages) {
    if (message.toLowerCase().includes("confirmation")) {
      mapped.confirm_password = mapped.confirm_password || message;
      continue;
    }
    const match = fieldErrorMatchers.find(([, label]) => message.startsWith(label));
    if (match) {
      mapped[match[0]] = mapped[match[0]] || message;
    }
  }
  return mapped;
}

function registrationMessages(fields) {
  const messages = [];
  if (!fields.full_name.trim()) {
    messages.push("Full name is required.");
  } else if (fields.full_name.trim().length > 120) {
    messages.push("Full name must be 120 characters or fewer.");
  }
  if (!fields.email.trim()) {
    messages.push("Email address is required.");
  }
  if (!fields.password) {
    messages.push("Password is required.");
  } else if (fields.password.length > 1024) {
    messages.push("Password must be 1024 characters or fewer.");
  }
  if (!fields.confirm_password) {
    messages.push("Password confirmation is required.");
  } else if (fields.password && fields.password !== fields.confirm_password) {
    messages.push("Password confirmation does not match.");
  }
  return messages;
}

export default function RegisterPage() {
  useDocumentTitle("Register");
  const navigate = useNavigate();
  const [fields, setFields] = useState({
    full_name: "",
    email: "",
    password: "",
    confirm_password: "",
  });
  const [fieldErrors, setFieldErrors] = useState({});
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  function updateField(name, value) {
    setFields((current) => ({ ...current, [name]: value }));
  }

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");
    const localMessages = registrationMessages(fields);
    if (localMessages.length) {
      setFieldErrors(errorsByField(localMessages));
      setError(localMessages[0]);
      return;
    }
    setFieldErrors({});
    setLoading(true);
    try {
      await registerCustomer(fields);
      navigate("/login", {
        replace: true,
        state: { notice: "Registration successful. You can now log in." },
      });
    } catch (caught) {
      if (caught instanceof ApiError) {
        setError(caught.message);
        if (caught.errors.length) {
          setFieldErrors(errorsByField(caught.errors));
        }
      } else {
        setError("The service is temporarily unavailable.");
      }
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="mx-auto w-full max-w-md space-y-4">
      <AppCard
        title="Open a customer account"
        description="Registration stores only an Argon2id hash. The role is assigned by Flask."
      >
        <form className="space-y-4" onSubmit={handleSubmit} noValidate>
          <FormField id="register-name" label="Full name" error={fieldErrors.full_name}>
            <input
              id="register-name"
              name="full_name"
              type="text"
              className="input input-bordered w-full"
              autoComplete="name"
              maxLength={120}
              value={fields.full_name}
              onChange={(event) => updateField("full_name", event.target.value)}
              disabled={loading}
              required
            />
          </FormField>
          <FormField id="register-email" label="Email address" error={fieldErrors.email}>
            <input
              id="register-email"
              name="email"
              type="email"
              className="input input-bordered w-full"
              autoComplete="email"
              value={fields.email}
              onChange={(event) => updateField("email", event.target.value)}
              disabled={loading}
              required
            />
          </FormField>
          <FormField
            id="register-password"
            label="Password"
            hint="Required. Flask accepts passwords of 1024 characters or fewer."
            error={fieldErrors.password}
          >
            <PasswordInput
              id="register-password"
              name="password"
              autoComplete="new-password"
              value={fields.password}
              onChange={(event) => updateField("password", event.target.value)}
              disabled={loading}
              required
            />
          </FormField>
          <FormField
            id="register-confirm"
            label="Confirm password"
            error={
              fieldErrors.confirm_password ||
              (fields.confirm_password && fields.password && fields.password !== fields.confirm_password
                ? "Password confirmation does not match."
                : "")
            }
          >
            <PasswordInput
              id="register-confirm"
              name="confirm_password"
              autoComplete="new-password"
              value={fields.confirm_password}
              onChange={(event) => updateField("confirm_password", event.target.value)}
              disabled={loading}
              required
            />
          </FormField>
          {error ? <AppAlert tone="error">{error}</AppAlert> : null}
          <AppButton type="submit" className="w-full" disabled={loading}>
            {loading ? "Creating account…" : "Create account"}
          </AppButton>
        </form>
        <p className="mt-4 text-sm">
          Already registered?{" "}
          <Link to="/login" className="link link-primary">
            Log in
          </Link>
        </p>
      </AppCard>
      <div className="space-y-3">
        <SecurityIndicator />
        <AppAlert>New accounts are customers only. A role submitted from the browser is ignored.</AppAlert>
        <p className="text-sm leading-relaxed text-base-content/70">
          Validation messages match Flask. This form does not decide whether an account is created.
        </p>
      </div>
    </div>
  );
}
