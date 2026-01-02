import { createContext, useContext, useState, useEffect } from "react";
import axios from "axios";

const AuthContext = createContext(null);

const API_URL = process.env.REACT_APP_BACKEND_URL;

export const AuthProvider = ({ children }) => {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);
  const [activePropertyId, setActivePropertyId] = useState(null);

  useEffect(() => {
    const token = localStorage.getItem("token");
    if (token) {
      fetchUser(token);
    } else {
      setLoading(false);
    }
  }, []);

  const fetchUser = async (token) => {
    try {
      const response = await axios.get(`${API_URL}/api/auth/me`, {
        headers: { Authorization: `Bearer ${token}` }
      });
      setUser(response.data);
      setActivePropertyId(response.data.active_property_id);
    } catch (error) {
      localStorage.removeItem("token");
    } finally {
      setLoading(false);
    }
  };

  const login = async (email, password) => {
    const response = await axios.post(`${API_URL}/api/auth/login`, { email, password });
    localStorage.setItem("token", response.data.token);
    setUser(response.data.user);
    setActivePropertyId(response.data.user.active_property_id);
    return response.data;
  };

  const register = async (data) => {
    const response = await axios.post(`${API_URL}/api/auth/register`, data);
    localStorage.setItem("token", response.data.token);
    setUser(response.data.user);
    setActivePropertyId(response.data.user.active_property_id);
    return response.data;
  };

  const logout = () => {
    localStorage.removeItem("token");
    setUser(null);
    setActivePropertyId(null);
  };

  const switchProperty = async (propertyId) => {
    try {
      const token = localStorage.getItem("token");
      await axios.post(`${API_URL}/api/properties/${propertyId}/set-active`, {}, {
        headers: { Authorization: `Bearer ${token}` }
      });
      setActivePropertyId(propertyId);
      // Update user state
      setUser(prev => ({ ...prev, active_property_id: propertyId }));
    } catch (error) {
      console.error("Failed to switch property:", error);
      throw error;
    }
  };

  const getToken = () => localStorage.getItem("token");

  return (
    <AuthContext.Provider value={{ 
      user, 
      login, 
      register, 
      logout, 
      loading, 
      getToken, 
      activePropertyId, 
      switchProperty 
    }}>
      {children}
    </AuthContext.Provider>
  );
};

export const useAuth = () => {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error("useAuth must be used within AuthProvider");
  }
  return context;
};
