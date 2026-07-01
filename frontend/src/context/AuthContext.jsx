import React, { createContext, useState, useEffect, useContext } from 'react';
import client, { setAuthToken, clearAuthToken } from '../api/client';

const AuthContext = createContext(null);

export const AuthProvider = ({ children }) => {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

  // Restore session using HttpOnly cookie on page load
  useEffect(() => {
    const checkSession = async () => {
      try {
        const response = await client.post('/api/v1/auth/token/refresh/', {});
        const { access } = response.data;
        setAuthToken(access);

        // Fetch basic details or decode role from JWT, or get user state from logout check
        // For MVP, we can hit GET profile after setting token to check who logged in
        // or decoding the JWT payload which is cleaner.
        // Let's decode or simply fetch user identity
        // We will decode JWT parts in frontend since simplejwt embeds email and role
        const payload = JSON.parse(atob(access.split('.')[1]));
        setUser({
          id: payload.user_id,
          role: payload.role,
          businessId: payload.business_id,
          email: payload.email || 'User'
        });
      } catch (err) {
        // No active session/cookie, clean state
        clearAuthToken();
        setUser(null);
      } finally {
        setLoading(false);
      }
    };

    checkSession();

    // Listen to session expiry event from API client
    const handleAuthExpired = () => {
      setUser(null);
      clearAuthToken();
    };

    window.addEventListener('auth-expired', handleAuthExpired);
    return () => window.removeEventListener('auth-expired', handleAuthExpired);
  }, []);

  const login = async (email, password, role) => {
    try {
      const response = await client.post('/api/v1/auth/login/', { email, password, role });
      const { access, user: userData } = response.data;
      
      setAuthToken(access);
      
      // Load business_id from token payload for convenience
      const payload = JSON.parse(atob(access.split('.')[1]));
      
      setUser({
        id: userData.id,
        email: userData.email,
        role: userData.role,
        businessId: payload.business_id,
      });
      return { success: true };
    } catch (err) {
      return { success: false, error: err.normalized?.message || 'Login failed' };
    }
  };

  const signup = async (data) => {
    try {
      const response = await client.post('/api/v1/auth/signup/', data);
      const { access, user: userData } = response.data;
      
      setAuthToken(access);
      
      const payload = JSON.parse(atob(access.split('.')[1]));
      
      setUser({
        id: userData.id,
        email: userData.email,
        role: userData.role,
        businessId: payload.business_id,
      });
      return { success: true };
    } catch (err) {
      return { success: false, error: err.normalized?.message || 'Signup failed' };
    }
  };

  const logout = async () => {
    try {
      await client.post('/api/v1/auth/logout/');
    } catch (err) {
      // ignore logout failures (e.g. if access expired, cookie is cleared anyway)
    } finally {
      clearAuthToken();
      setUser(null);
    }
  };

  return (
    <AuthContext.Provider value={{ user, loading, login, signup, logout }}>
      {children}
    </AuthContext.Provider>
  );
};

export const useAuth = () => useContext(AuthContext);
