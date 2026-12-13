import { createContext, useCallback, useContext, useEffect, useState } from "react";
import { api, getToken, setToken } from "./api.js";

const AuthContext = createContext(null);
export const useAuth = () => useContext(AuthContext);

const ROLE_LABELS = { worker: "Worker", employer: "Employer", admin: "Administrator" };

function decorate(user) {
  if (!user) return null;
  const profile = user.profile || {};
  return {
    ...user,
    is_worker: user.role === "worker",
    is_employer: user.role === "employer",
    one_time: user.role === "employer" && profile.employer_type === "one_time",
    is_platform_admin: user.role === "admin",
    role_display: ROLE_LABELS[user.role] || user.role,
    shown_name: user.role === "employer" ? profile.business_name || user.name : user.name,
    picture: user.role === "employer" ? profile.logo : user.role === "worker" ? profile.photo : null,
  };
}

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(Boolean(getToken()));

  const refresh = useCallback(async () => {
    if (!getToken()) { setUser(null); setLoading(false); return; }
    try { setUser(decorate(await api("/auth/me/"))); } catch { setToken(null); setUser(null); }
    setLoading(false);
  }, []);

  useEffect(() => {
    refresh();
    const onLogout = () => setUser(null);
    window.addEventListener("kaziflex-logout", onLogout);
    return () => window.removeEventListener("kaziflex-logout", onLogout);
  }, [refresh]);

  const signIn = (data) => { setToken(data.token); setUser(decorate(data.user)); };
  const signOut = async () => {
    try { await api("/auth/logout/", { method: "POST" }); } catch {  }
    setToken(null); setUser(null);
  };
  const setUnread = (n) => setUser((u) => (u ? { ...u, unread_notifications: n } : u));

  return <AuthContext.Provider value={{ user, loading, signIn, signOut, refresh, setUnread }}>{children}</AuthContext.Provider>;
}

export const homeFor = (user) =>
  !user ? "/accounts/login" : user.role === "employer" ? "/employer/dashboard" : user.role === "worker" ? "/worker/dashboard" : "/portal";
