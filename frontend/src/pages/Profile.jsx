
import { useAuth } from "../context/AuthContext";
import {
  UserRound,
  Mail,
  ShieldCheck,
  Fingerprint,
} from "lucide-react";

export default function Profile() {
  const { user } = useAuth();

  return (
    <div className="profile-page">
      <div className="profile-heading">
        <span className="profile-eyebrow">
          <ShieldCheck size={16} />
          ACCOUNT MANAGEMENT
        </span>
        <h1>My Profile</h1>
        <p>View your account information and authentication details.</p>
      </div>

      <section className="profile-card">
        <div className="profile-banner" />

        <div className="profile-user-section">
          <div className="profile-avatar">
            <UserRound size={35} />
          </div>

          <div className="profile-user-info">
            <h2>{user?.email?.split("@")[0] || "User"}</h2>
            <p>Personal account</p>
          </div>
        </div>

        <div className="profile-details">
          <div className="profile-detail-item">
            <div className="profile-detail-icon">
              <Mail size={19} />
            </div>
            <div>
              <span>Email address</span>
              <strong>{user?.email || "Not available"}</strong>
            </div>
          </div>

          <div className="profile-detail-item">
            <div className="profile-detail-icon">
              <Fingerprint size={19} />
            </div>
            <div>
              <span>Account ID</span>
              <strong>{user?.id || "Not available"}</strong>
            </div>
          </div>

          <div className="profile-detail-item">
            <div className="profile-detail-icon">
              <ShieldCheck size={19} />
            </div>
            <div>
              <span>Authentication</span>
              <strong>Authenticated session</strong>
            </div>
          </div>
        </div>
      </section>

      <div className="profile-security-note">
        <ShieldCheck size={20} />
        <div>
          <strong>Account security</strong>
          <p>
            Your account uses token-based authentication.
            Your private credentials are not displayed here.
          </p>
        </div>
      </div>

      <div className="profile-disclaimer">
        GlucoCare AI is a health-monitoring research prototype.
        This profile page displays account information only.
      </div>
    </div>
  );
}
