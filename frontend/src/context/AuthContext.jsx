import React, { createContext, useContext, useEffect, useState } from "react";
import { api } from "../api/client";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(() => {
    const saved = localStorage.getItem("drainvision_user");
    return saved ? JSON.parse(saved) : null;
  });
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    const token = localStorage.getItem("drainvision_token");
    if (token && !user) {
      api
        .getMe()
        .then((u) => {
          setUser(u);
          localStorage.setItem("drainvision_user", JSON.stringify(u));
        })
        .catch(() => {
          localStorage.removeItem("drainvision_token");
          localStorage.removeItem("drainvision_user");
        });
    }
  }, []);

  const saveSession = (data) => {
    localStorage.setItem("drainvision_token", data.access_token);
    localStorage.setItem("drainvision_user", JSON.stringify(data.user));
    setUser(data.user);
  };

  const login = async (username, password) => {
    setLoading(true);
    try {
      const data = await api.login(username, password);
      saveSession(data);
      return data.user;
    } finally {
      setLoading(false);
    }
  };

  const demoLogin = async () => {
    setLoading(true);
    try {
      const data = await api.demoLogin();
      saveSession(data);
      return data.user;
    } finally {
      setLoading(false);
    }
  };

  const logout = () => {
    localStorage.removeItem("drainvision_token");
    localStorage.removeItem("drainvision_user");
    setUser(null);
  };

  return (
    <AuthContext.Provider value={{ user, loading, login, demoLogin, logout }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  return useContext(AuthContext);
}
