import {
  createContext,
  useContext,
  useState,
  useEffect,
  useCallback,
  useRef,
} from "react";
import { authAPI } from "../services/api";

const AuthContext = createContext(null);

// A non-secret hint that this browser has logged in before. The session itself
// stays in httpOnly cookies; this only lets first-time visitors skip the
// /auth/me check, which would otherwise log a 401 error in the console.
const SESSION_HINT = "rr_signed_in";
const hint = {
  get: () => {
    try {
      return localStorage.getItem(SESSION_HINT) === "1";
    } catch {
      return true;
    }
  },
  set: () => {
    try {
      localStorage.setItem(SESSION_HINT, "1");
    } catch {
      /* storage blocked */
    }
  },
  clear: () => {
    try {
      localStorage.removeItem(SESSION_HINT);
    } catch {
      /* storage blocked */
    }
  },
};

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [profile, setProfile] = useState(null);
  const [loading, setLoading] = useState(true);

  const hasFetched = useRef(false);

  const fetchProfile = useCallback(async (role) => {
    try {
      if (role === "candidate") {
        const { data } = await authAPI.getCandidateProfile();
        setProfile(data);
      } else if (role === "recruiter") {
        const { data } = await authAPI.getRecruiterProfile();
        setProfile(data);
      }
    } catch {
      setProfile(null);
    }
  }, []);

  useEffect(() => {
    // Guard against StrictMode double-invocation
    if (hasFetched.current) return;
    hasFetched.current = true;

    if (!hint.get()) {
      // Never logged in from this browser, so there is no session to check
      setLoading(false);
      return;
    }

    authAPI
      .me()
      .then(({ data }) => {
        setUser(data);
        fetchProfile(data.role);
      })
      .catch(() => {
        hint.clear();
        setUser(null);
        setProfile(null);
      })
      .finally(() => setLoading(false));
  }, [fetchProfile]);

  const login = useCallback(
    async (email, password) => {
      const { data } = await authAPI.login({ email, password });
      hint.set();
      setUser(data.user);
      await fetchProfile(data.user.role);
      return data.user;
    },
    [fetchProfile],
  );

  const register = useCallback(
    async (formData) => {
      const { data } = await authAPI.register(formData);
      hint.set();
      setUser(data.user);
      await fetchProfile(data.user.role);
      return data.user;
    },
    [fetchProfile],
  );

  const logout = useCallback(async () => {
    // Best-effort server-side logout (blacklists the refresh token) — even
    // if it fails (e.g. already expired), we still clear local state below.
    try {
      await authAPI.logout();
    } catch {
      /* ignore */
    }
    hint.clear();
    setUser(null);
    setProfile(null);
  }, []);

  const clearSession = useCallback(() => {
    hint.clear();
    setUser(null);
    setProfile(null);
  }, []);

  const refreshProfile = useCallback(() => {
    if (user) fetchProfile(user.role);
  }, [user, fetchProfile]);

  const updateUser = useCallback((updates) => {
    setUser((prev) => ({ ...prev, ...updates }));
  }, []);

  return (
    <AuthContext.Provider
      value={{
        user,
        profile,
        loading,
        isAuthenticated: !!user,
        isCandidate: user?.role === "candidate",
        isRecruiter: user?.role === "recruiter",
        login,
        register,
        logout,
        clearSession,
        refreshProfile,
        updateUser,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used within AuthProvider");
  return ctx;
}
