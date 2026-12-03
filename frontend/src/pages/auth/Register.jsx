
import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { Eye, EyeOff, ArrowRight, LoaderCircle, Check } from "lucide-react";
import AuthLayout from "../../components/auth/AuthLayout";
import { useAuth } from "../../context/AuthContext";

export default function Register() {
  const navigate = useNavigate();
  const { register } = useAuth();

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [showConfirm, setShowConfirm] = useState(false);
  const [acceptedTerms, setAcceptedTerms] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const passwordValid = password.length >= 12;
  const passwordsMatch =
    password.length > 0 && password === confirmPassword;

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");
    setSuccess("");

    if (!passwordValid) {
      setError("Password must contain at least 12 characters.");
      return;
    }

    if (!passwordsMatch) {
      setError("Passwords do not match.");
      return;
    }

    if (!acceptedTerms) {
      setError("Please accept the terms and privacy notice.");
      return;
    }

    try {
      setSubmitting(true);

      await register(email.trim(), password);

      setSuccess("Your account has been created. Redirecting to login...");

      setTimeout(() => navigate("/login"), 1200);
    } catch (err) {
      const detail = err.response?.data?.detail;

      if (Array.isArray(detail)) {
        setError(detail.map(item => item.msg).join(", "));
      } else {
        setError(detail || "Registration failed. Please try again.");
      }
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <AuthLayout pageType="register">
      <div className="auth-heading">
        <span className="auth-step">PATIENT ACCOUNT REGISTRATION</span>
        <h2>Create your account</h2>
        <p>Start managing your glucose and nutritional records.</p>
      </div>

      <form className="auth-form" onSubmit={handleSubmit}>
        <label>Email address</label>
        <input
          type="email"
          placeholder="you@example.com"
          value={email}
          onChange={e => setEmail(e.target.value)}
          autoComplete="email"
          required
        />

        <label>Create password</label>
        <div className="password-wrapper">
          <input
            type={showPassword ? "text" : "password"}
            placeholder="At least 12 characters"
            value={password}
            onChange={e => setPassword(e.target.value)}
            autoComplete="new-password"
            maxLength={128}
            required
          />
          <button type="button" onClick={() => setShowPassword(!showPassword)}>
            {showPassword ? <EyeOff size={18} /> : <Eye size={18} />}
          </button>
        </div>

        <div className="password-requirement">
          <Check size={14} color={passwordValid ? "#168e77" : "#9aa6af"} />
          <span className={passwordValid ? "valid-text" : ""}>
            Minimum 12 characters
          </span>
        </div>

        <label>Confirm password</label>
        <div className="password-wrapper">
          <input
            type={showConfirm ? "text" : "password"}
            placeholder="Re-enter your password"
            value={confirmPassword}
            onChange={e => setConfirmPassword(e.target.value)}
            autoComplete="new-password"
            maxLength={128}
            required
          />
          <button type="button" onClick={() => setShowConfirm(!showConfirm)}>
            {showConfirm ? <EyeOff size={18} /> : <Eye size={18} />}
          </button>
        </div>

        {confirmPassword && (
          <p className={passwordsMatch ? "match-success" : "match-error"}>
            {passwordsMatch ? "Passwords match" : "Passwords do not match"}
          </p>
        )}

        <label className="terms-row">
          <input
            type="checkbox"
            checked={acceptedTerms}
            onChange={e => setAcceptedTerms(e.target.checked)}
          />
          <span>
            I agree to the terms of use and privacy notice.
          </span>
        </label>

        {error && <div className="auth-error">{error}</div>}
        {success && <div className="auth-success">{success}</div>}

        <button className="auth-submit" type="submit" disabled={submitting}>
          {submitting ? (
            <><LoaderCircle className="spin" size={18} /> Creating account...</>
          ) : (
            <>Create account <ArrowRight size={17} /></>
          )}
        </button>
      </form>

      <div className="auth-switch">
        Already have an account? <Link to="/login">Sign in</Link>
      </div>
    </AuthLayout>
  );
}
