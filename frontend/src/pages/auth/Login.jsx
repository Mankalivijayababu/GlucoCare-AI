
import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { Eye, EyeOff, ArrowRight, LoaderCircle } from "lucide-react";
import AuthLayout from "../../components/auth/AuthLayout";
import { useAuth } from "../../context/AuthContext";

export default function Login() {
  const navigate = useNavigate();
  const { login } = useAuth();

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");

    try {
      setSubmitting(true);
      await login(email.trim(), password);
      navigate("/dashboard", { replace: true });
    } catch (err) {
      setError(
        err.response?.data?.detail ||
        "Unable to sign in. Please check your connection."
      );
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <AuthLayout pageType="login">
      <div className="auth-heading">
        <span className="auth-step">PATIENT PORTAL</span>
        <h2>Welcome back</h2>
        <p>Sign in to access your personal health dashboard.</p>
      </div>

      <form className="auth-form" onSubmit={handleSubmit}>
        <label>Email address</label>
        <input
          type="email"
          placeholder="you@example.com"
          value={email}
          onChange={e => setEmail(e.target.value)}
          autoComplete="username"
          required
        />

        <div className="label-row">
          <label>Password</label>
          <span className="forgot-link">Password recovery unavailable</span>
        </div>

        <div className="password-wrapper">
          <input
            type={showPassword ? "text" : "password"}
            placeholder="Enter your password"
            value={password}
            onChange={e => setPassword(e.target.value)}
            autoComplete="current-password"
            required
          />
          <button type="button" onClick={() => setShowPassword(!showPassword)}>
            {showPassword ? <EyeOff size={18} /> : <Eye size={18} />}
          </button>
        </div>

        {error && <div className="auth-error">{error}</div>}

        <button className="auth-submit" type="submit" disabled={submitting}>
          {submitting ? (
            <><LoaderCircle className="spin" size={18} /> Signing in...</>
          ) : (
            <>Sign in to your account <ArrowRight size={17} /></>
          )}
        </button>
      </form>

      <div className="auth-switch">
        New to GlucoCare AI? <Link to="/register">Create an account</Link>
      </div>
    </AuthLayout>
  );
}
