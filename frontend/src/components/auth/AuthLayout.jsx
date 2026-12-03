
import {
  Activity,
  ShieldCheck,
  HeartPulse,
  Brain,
  ArrowRight,
} from "lucide-react";

export default function AuthLayout({ children, pageType = "login" }) {
  return (
    <div className="auth-shell">
      <section className="auth-visual">
        <div className="auth-brand">
          <div className="auth-brand-icon">
            <Activity size={25} />
          </div>

          <div>
            <h2>GlucoCare <span>AI</span></h2>
            <p>INTELLIGENT DIABETES MANAGEMENT</p>
          </div>
        </div>

        <div className="auth-visual-content">
          <span className="auth-eyebrow">
            <span /> PERSONALIZED HEALTH MONITORING
          </span>

          <h1>
            Understand your glucose.
            <br />
            <span>Take charge of your health.</span>
          </h1>

          <p className="auth-description">
            Monitor glucose patterns, explore AI-assisted forecasts,
            and understand your nutritional intake through one
            integrated health platform.
          </p>

          <div className="auth-feature-list">
            <div>
              <div className="auth-feature-icon blue">
                <Activity size={19} />
              </div>
              <span>
                <strong>Glycemic monitoring</strong>
                <small>Track glucose trends and forecasts</small>
              </span>
            </div>

            <div>
              <div className="auth-feature-icon green">
                <HeartPulse size={19} />
              </div>
              <span>
                <strong>Nutrition intelligence</strong>
                <small>Understand food and macronutrients</small>
              </span>
            </div>

            <div>
              <div className="auth-feature-icon purple">
                <Brain size={19} />
              </div>
              <span>
                <strong>AI-assisted insights</strong>
                <small>Explore personalized data patterns</small>
              </span>
            </div>
          </div>
        </div>

        <div className="auth-visual-footer">
          <ShieldCheck size={16} />
          <span>Designed for personal health data monitoring</span>
        </div>

        <div className="auth-decoration auth-decoration-one" />
        <div className="auth-decoration auth-decoration-two" />
      </section>

      <section className="auth-form-section">
        <div className="auth-form-container">
          <div className="auth-mobile-brand">
            <Activity size={22} /> GlucoCare AI
          </div>

          {children}

          <div className="auth-form-footer">
            <ShieldCheck size={14} />
            Your account is protected by authenticated access.
          </div>
        </div>
      </section>
    </div>
  );
}
