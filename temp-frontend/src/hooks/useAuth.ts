import { useState, useEffect } from 'react';

interface User {
  username: string;
  role: string;
}

interface AuthState {
  isAuthenticated: boolean;
  user: User | null;
  token: string | null;
}

export const useAuth = () => {
  const [authState, setAuthState] = useState<AuthState>({
    isAuthenticated: false,
    user: null,
    token: null,
  });
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    // Check for existing token in localStorage
    const token = localStorage.getItem('liquidwatch_token');
    const user = localStorage.getItem('liquidwatch_user');
    
    if (token && user) {
      setAuthState({
        isAuthenticated: true,
        user: JSON.parse(user),
        token,
      });
    }
    
    setIsLoading(false);
  }, []);

  const login = async (username: string, password: string) => {
    try {
      const response = await fetch('/auth/login', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ username, password }),
      });

      if (response.ok) {
        const data = await response.json();
        const user = { username, role: 'admin' };
        
        localStorage.setItem('liquidwatch_token', data.access_token);
        localStorage.setItem('liquidwatch_user', JSON.stringify(user));
        
        setAuthState({
          isAuthenticated: true,
          user,
          token: data.access_token,
        });
        
        return { success: true };
      } else {
        return { success: false, error: 'Invalid credentials' };
      }
    } catch (error) {
      return { success: false, error: 'Network error' };
    }
  };

  const logout = () => {
    localStorage.removeItem('liquidwatch_token');
    localStorage.removeItem('liquidwatch_user');
    
    setAuthState({
      isAuthenticated: false,
      user: null,
      token: null,
    });
  };

  return {
    ...authState,
    isLoading,
    login,
    logout,
  };
}; 