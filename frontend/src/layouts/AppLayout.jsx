import { useState } from "react";
import {
  Activity,
  Bell,
  BrainCircuit,
  ChartLine,
  ChevronRight,
  HeartPulse,
  History,
  LayoutDashboard,
  LogOut,
  Menu,
  ShieldCheck,
  Utensils,
  UserRound,
  X,
} from "lucide-react";

import { NavLink, Outlet, useLocation } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

const navigation = [
  { label: "Overview", path: "/dashboard", icon: LayoutDashboard },
  { label: "Glucose Monitoring", path: "/glucose", icon: ChartLine },
  { label: "Food & Nutrition", path: "/food", icon: Utensils },
  { label: "AI Insights", path: "/insights", icon: BrainCircuit },
  { label: "History", path: "/history", icon: History },
  { label: "Profile", path: "/profile", icon: UserRound },
  { label: "Blood Pressure", path: "/blood-pressure", icon: HeartPulse },
];

const pageTitles = {
  "/dashboard": "Overview",
  "/glucose": "Glucose Monitoring",
  "/blood-pressure": "Blood Pressure",
  "/insights": "AI Insights",
  "/food": "Food & Nutrition",
  "/history": "History",
  "/profile": "Profile",
};

export default function AppLayout() {
  const { user, logout } = useAuth();
  const location = useLocation();

  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [loggingOut, setLoggingOut] = useState(false);

  const currentPage =
    pageTitles[location.pathname] || "Workspace";

  async function handleLogout() {
    try {
      setLoggingOut(true);
      await logout();
    } catch {
      // AuthContext handles local session cleanup.
    } finally {
      setLoggingOut(false);
    }
  }

  return (
    <div className="dashboard-layout">
      {mobileMenuOpen && (
        <button
          className="dashboard-mobile-overlay"
          onClick={() => setMobileMenuOpen(false)}
          aria-label="Close navigation"
        />
      )}

      <aside
        className={`dashboard-sidebar ${
          mobileMenuOpen ? "sidebar-open" : ""
        }`}
      >
        <div className="dashboard-brand">
          <div className="dashboard-brand-icon">
            <Activity size={23} />
          </div>

          <div>
            <h2>
              GlucoCare <span>AI</span>
            </h2>
            <p>DIABETES MANAGEMENT</p>
          </div>

          <button
            className="sidebar-close"
            onClick={() => setMobileMenuOpen(false)}
            aria-label="Close menu"
          >
            <X size={19} />
          </button>
        </div>

        <div className="sidebar-section-label">
          WORKSPACE
        </div>

        <nav className="dashboard-nav">
          {navigation.map(({ label, path, icon: Icon }) => (
            <NavLink
              key={path}
              to={path}
              end={path === "/dashboard"}
              className={({ isActive }) =>
                `dashboard-nav-link ${isActive ? "active" : ""}`
              }
              onClick={() => setMobileMenuOpen(false)}
            >
              <Icon size={18} />
              <span>{label}</span>

              {path === "/dashboard" && (
                <span className="nav-active-dot" />
              )}
            </NavLink>
          ))}
        </nav>

        <div className="sidebar-bottom">
          <div className="sidebar-security">
            <ShieldCheck size={19} />

            <div>
              <strong>Secure workspace</strong>
              <small>Authenticated session</small>
            </div>
          </div>

          <button
            className="dashboard-logout"
            onClick={handleLogout}
            disabled={loggingOut}
          >
            <LogOut size={18} />
            {loggingOut ? "Signing out..." : "Sign out"}
          </button>
        </div>
      </aside>

      <main className="dashboard-main">
        <header className="dashboard-topbar">
          <button
            className="mobile-menu-button"
            onClick={() => setMobileMenuOpen(true)}
            aria-label="Open navigation"
          >
            <Menu size={21} />
          </button>

          <div className="topbar-breadcrumb">
            <span>Workspace</span>
            <ChevronRight size={14} />
            <strong>{currentPage}</strong>
          </div>

          <div className="topbar-actions">
            <button
              className="topbar-icon-button"
              aria-label="Notifications"
            >
              <Bell size={19} />
            </button>

            <div className="topbar-user">
              <div className="user-avatar">
                <UserRound size={19} />
              </div>

              <div>
                <strong>
                  {user?.email?.split("@")[0] ?? "User"}
                </strong>
                <small>Personal account</small>
              </div>
            </div>
          </div>
        </header>

        <Outlet />
      </main>
    </div>
  );
}