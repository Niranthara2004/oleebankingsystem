import { useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import AppAlert from "../../components/AppAlert.jsx";
import AppButton from "../../components/AppButton.jsx";
import AppCard from "../../components/AppCard.jsx";
import FormField from "../../components/FormField.jsx";
import PasswordInput from "../../components/PasswordInput.jsx";
import SecurityIndicator from "../../components/SecurityIndicator.jsx";
import { useSession } from "../../hooks/useSession.jsx";
import useDocumentTitle from "../../hooks/useDocumentTitle.js";
import { ApiError } from "../../services/http.js";
import { loginWithPassword, readSession } from "../../services/auth.js";

function destinationForRole(role) {
  return role === "administrator" ? "/admin/dashboard" : "/customer/dashboard";
}

export default function LoginPage() {
  useDocumentTitle("Log in");
  const navigate = useNavigate();
  const location = useLocation();
  const { setUser } = useSession();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [notice, setNotice] = useState(location.state?.notice || "");
  const [loading, setLoading] = useState(false);

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");
    setNotice("");
    setLoading(true);
    try {
      await loginWithPassword(email, password);
      const session = await readSession();
      setUser(session.user);
      navigate(destinationForRole(session.user?.role), { replace: true });
    } catch (caught) {
      if (caught instanceof ApiError) {
        setError(caught.message);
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
        title="Log in to SecureBank"
        description="Credentials are verified with Argon2id on Flask. The browser does not hash or store passwords."
      >
        <form className="space-y-4" onSubmit={handleSubmit} noValidate>
          <FormField id="login-email" label="Email address">
            <input
              id="login-email"
              name="email"
              type="email"
              className="input input-bordered w-full"
              autoComplete="username"
              value={email}
              onChange={(event) => setEmail(event.target.value)}
              disabled={loading}
              required
            />
          </FormField>
          <FormField id="login-password" label="Password">
            <PasswordInput
              id="login-password"
              name="password"
              autoComplete="current-password"
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              disabled={loading}
              required
            />
          </FormField>
          {notice ? <AppAlert>{notice}</AppAlert> : null}
          {error ? <AppAlert tone="error">{error}</AppAlert> : null}
          <AppButton type="submit" className="w-full" disabled={loading}>
            {loading ? "Signing in…" : "Log in"}
          </AppButton>
        </form>
        <p className="mt-4 text-sm">
          Need an account?{" "}
          <Link to="/register" className="link link-primary">
            Register as a customer
          </Link>
        </p>
      </AppCard>
      <div className="space-y-3">
        <SecurityIndicator />
        <AppAlert>
          Session cookies are HttpOnly and SameSite=Lax. React does not keep a JWT or a role in localStorage.
        </AppAlert>
        <p className="text-sm leading-relaxed text-base-content/70">
          Failed sign-in uses a generic message. The server does not reveal whether an email exists.
        </p>
      </div>
    </div>
  );
}
