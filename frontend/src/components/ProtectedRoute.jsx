import { Navigate, useLocation } from "react-router-dom";
import { useAuth } from "../contexts/AuthContext";

export default function ProtectedRoute({ children, role }) {
  const { isAuthenticated, isCandidate, isRecruiter, loading } = useAuth();
  const location = useLocation();

  if (loading) {
    return (
      <div
        className="min-h-[60vh] flex items-center justify-center"
        role="status"
        aria-label="Checking authentication"
      >
        <div className="w-8 h-8 border-4 border-brand-200 border-t-brand-600 rounded-full animate-spin" />
      </div>
    );
  }

  if (!isAuthenticated) {
    return (
      <Navigate
        to={`/login?next=${encodeURIComponent(location.pathname)}`}
        replace
      />
    );
  }

  if (role === "candidate" && !isCandidate) {
    return <Navigate to="/recruiter/dashboard" replace />;
  }

  if (role === "recruiter" && !isRecruiter) {
    return <Navigate to="/dashboard" replace />;
  }

  return children;
}
