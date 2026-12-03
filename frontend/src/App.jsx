import {
  BrowserRouter,
  Navigate,
  Outlet,
  Route,
  Routes,
} from "react-router-dom";

import { AuthProvider, useAuth } from "./context/AuthContext";
import AppLayout from "./layouts/AppLayout";

import AIAnalysis from "./pages/AIAnalysis";
import Profile from "./pages/Profile";
import Dashboard from "./pages/Dashboard";
import History from "./pages/History";
import GlucoseMonitoring from "./pages/GlucoseMonitoring";
import BloodPressure from "./pages/BloodPressure";
import FoodNutrition from "./pages/FoodNutrition";
import Login from "./pages/auth/Login";
import Register from "./pages/auth/Register";

function LoadingScreen() {
  return (
    <div className="auth-loading">
      <div className="loading-spinner" />
      <p>Verifying your secure session...</p>
    </div>
  );
}

function ProtectedRoute() {
  const { isAuthenticated, loading } = useAuth();

  if (loading) return <LoadingScreen />;

  return isAuthenticated ? <Outlet /> : <Navigate to="/login" replace />;
}

function PublicRoute() {
  const { isAuthenticated, loading } = useAuth();

  if (loading) return <LoadingScreen />;

  return isAuthenticated
    ? <Navigate to="/dashboard" replace />
    : <Outlet />;
}

function AppRoutes() {
  return (
    <Routes>
      {/* Public routes */}
      <Route element={<PublicRoute />}>
        <Route path="/login" element={<Login />} />
        <Route path="/register" element={<Register />} />
      </Route>

      {/* Protected routes with shared layout */}
      <Route element={<ProtectedRoute />}>
        <Route element={<AppLayout />}>
          <Route path="/dashboard" element={<Dashboard />} />
          <Route path="/glucose" element={<GlucoseMonitoring />} />
          <Route path="/blood-pressure" element={<BloodPressure />} />
          <Route path="/insights" element={<AIAnalysis />} />
          <Route path="/food" element={<FoodNutrition />} />
          <Route path="/history" element={<History />} />
          <Route path="/profile" element={<Profile />} />
        </Route>
      </Route>

      <Route path="/" element={<Navigate to="/dashboard" replace />} />
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}

export default function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <AppRoutes />
      </AuthProvider>
    </BrowserRouter>
  );
}