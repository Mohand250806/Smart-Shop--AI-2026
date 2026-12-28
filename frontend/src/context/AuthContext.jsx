import { createContext, useCallback, useContext, useEffect, useState } from 'react';
import {
  clearStoredToken,
  fetchCurrentUser,
  getStoredToken,
  loginUser,
  logoutUser,
  registerUser,
  setStoredToken,
  updateUserProfile,
} from '../services/api';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(() => Boolean(getStoredToken()));

  const refreshProfile = useCallback(async () => {
    const token = getStoredToken();
    if (!token) {
      setUser(null);
      setLoading(false);
      return null;
    }
    try {
      setLoading(true);
      const profile = await fetchCurrentUser();
      setUser(profile);
      return profile;
    } catch {
      clearStoredToken();
      setUser(null);
      return null;
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    refreshProfile();
  }, [refreshProfile]);

  const login = useCallback(async (credentials) => {
    const rememberMe = Boolean(credentials.remember_me);
    const result = await loginUser({
      email: credentials.email,
      password: credentials.password,
      remember_me: rememberMe,
    });
    setStoredToken(result.access_token, rememberMe);
    setUser(result.user);
    return {
      user: result.user,
      guest_data_transferred: result.guest_data_transferred || null,
    };
  }, []);

  const register = useCallback(async (payload) => {
    const result = await registerUser(payload);
    setStoredToken(result.access_token, true);
    setUser(result.user);
    return {
      user: result.user,
      guest_data_transferred: result.guest_data_transferred || null,
    };
  }, []);

  const updateProfile = useCallback(async (payload) => {
    const updated = await updateUserProfile(payload);
    setUser(updated);
    return updated;
  }, []);

  const logout = useCallback(async () => {
    try {
      await logoutUser();
    } catch {
      // Clear local session even if server logout call fails
    }
    clearStoredToken();
    setUser(null);
  }, []);

  return (
    <AuthContext.Provider
      value={{
        user,
        loading,
        isAuthenticated: Boolean(user),
        login,
        register,
        updateProfile,
        logout,
        refreshProfile,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used within AuthProvider');
  return ctx;
}
