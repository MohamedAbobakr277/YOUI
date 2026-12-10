import { createContext, useContext, useState, useEffect, useRef, useCallback } from "react";
import { authApi } from "../api/auth";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [isLoading, setIsLoading] = useState(true);
  const [sessionError, setSessionError] = useState(false);
  const revision = useRef(0);

  const checkAuth = useCallback(async () => {
    const request = ++revision.current;
    setIsLoading(true);
    setSessionError(false);
    try {
      const profile = await authApi.getMe();
      if (request === revision.current) setUser(profile);
    } catch (error) {
      if (request !== revision.current) return;
      if (error.status === 401) setUser(null);
      else setSessionError(true);
    } finally {
      if (request === revision.current) setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    checkAuth();
    return () => { revision.current++; };
  }, [checkAuth]);

  const login = async (email, password) => {
    const result = await authApi.login(email, password);
    revision.current++;
    setUser(result.user);
    setSessionError(false);
    setIsLoading(false);
    return result;
  };

  const register = async (email, password) => {
    const userData = await authApi.register(email, password);
    return userData;
  };

  const logout = async () => {
    try {
      await authApi.logout();
    } catch (error) {
      console.error("Logout error:", error);
    } finally {
      setUser(null);
      revision.current++;
      setSessionError(false);
      setIsLoading(false);
    }
  };

  const value = {
    user,
    isAuthenticated: Boolean(user),
    sessionError,
    isLoading,
    login,
    register,
    logout,
    checkAuth,
  };

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error("useAuth must be used within an AuthProvider");
  }
  return context;
}
