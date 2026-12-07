import { createContext, useCallback, useContext, useEffect, useState } from 'react';
import apiClient, { tokenStorage } from '../api/client';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

  const loadCurrentUser = useCallback(async () => {
    const token = tokenStorage.getAccess();
    if (!token) {
      setUser(null);
      setLoading(false);
      return;
    }
    try {
      const res = await apiClient.get('/auth/me');
      setUser(res.data.data);
    } catch {
      tokenStorage.clear();
      setUser(null);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadCurrentUser();
    const handleExpired = () => {
      setUser(null);
    };
    window.addEventListener('agrimind:auth-expired', handleExpired);
    return () => window.removeEventListener('agrimind:auth-expired', handleExpired);
  }, [loadCurrentUser]);

  const login = async (email, password) => {
    const res = await apiClient.post('/auth/login', { email, password });
    const data = res.data.data;
    tokenStorage.setTokens(data.access_token, data.refresh_token);
    setUser(data.user);
    return data.user;
  };

  const register = async (payload) => {
    const res = await apiClient.post('/auth/register', payload);
    const data = res.data.data;
    tokenStorage.setTokens(data.access_token, data.refresh_token);
    setUser(data.user);
    return data.user;
  };

  const logout = async () => {
    try {
      const refreshToken = tokenStorage.getRefresh();
      if (tokenStorage.getAccess()) {
        await apiClient.post('/auth/logout', { refresh_token: refreshToken });
      }
    } catch {
      // Ignore network errors during logout cleanup
    } finally {
      tokenStorage.clear();
      setUser(null);
    }
  };

  const hasRole = (...roles) => Boolean(user && roles.includes(user.role));
  const hasPermission = (perm) => Boolean(user?.permissions?.includes(perm));

  return (
    <AuthContext.Provider
      value={{
        user,
        setUser,
        loading,
        login,
        register,
        logout,
        refreshUser: loadCurrentUser,
        hasRole,
        hasPermission,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error('useAuth must be used inside AuthProvider');
  }
  return ctx;
}
