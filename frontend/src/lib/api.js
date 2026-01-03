import axios from "axios";

const API_URL = process.env.REACT_APP_BACKEND_URL;

const api = axios.create({
  baseURL: `${API_URL}/api`,
});

api.interceptors.request.use((config) => {
  const token = localStorage.getItem("token");
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      localStorage.removeItem("token");
      window.location.href = "/login";
    }
    return Promise.reject(error);
  }
);

// Rooms
export const getRooms = () => api.get("/rooms");
export const getRoom = (id) => api.get(`/rooms/${id}`);
export const createRoom = (data) => api.post("/rooms", data);
export const updateRoom = (id, data) => api.put(`/rooms/${id}`, data);
export const deleteRoom = (id) => api.delete(`/rooms/${id}`);

// Bookings
export const getBookings = (params) => api.get("/bookings", { params });
export const getBooking = (id) => api.get(`/bookings/${id}`);
export const createBooking = (data) => api.post("/bookings", data);
export const updateBooking = (id, data) => api.put(`/bookings/${id}`, data);
export const deleteBooking = (id) => api.delete(`/bookings/${id}`);

// Calendar
export const getCalendarBookings = (start, end) => api.get("/calendar/bookings", { params: { start, end } });

// Rates
export const getRates = (roomId) => api.get("/rates", { params: roomId ? { room_id: roomId } : {} });
export const createRate = (data) => api.post("/rates", data);
export const updateRate = (id, data) => api.put(`/rates/${id}`, data);
export const deleteRate = (id) => api.delete(`/rates/${id}`);

// Guests
export const getGuests = () => api.get("/guests");
export const getGuest = (id) => api.get(`/guests/${id}`);
export const createGuest = (data) => api.post("/guests", data);

// Invoices
export const getInvoices = (params) => api.get("/invoices", { params });
export const getInvoice = (id) => api.get(`/invoices/${id}`);
export const createInvoice = (data) => api.post("/invoices", data);
export const updateInvoiceStatus = (id, status) => api.put(`/invoices/${id}/status?status=${status}`);
export const downloadInvoicePDF = (id) => api.get(`/invoices/${id}/pdf`, { responseType: "blob" });

// OTA Connections
export const getOTAConnections = () => api.get("/ota-connections");
export const createOTAConnection = (data) => api.post("/ota-connections", data);
export const updateOTAConnection = (id, data) => api.put(`/ota-connections/${id}`, data);
export const deleteOTAConnection = (id) => api.delete(`/ota-connections/${id}`);
export const syncOTAConnection = (id) => api.post(`/ota-connections/${id}/sync`);

// Calendar Export (iCal)
export const getCalendarExportToken = (propertyId) => api.get("/calendar/export/token", { params: propertyId ? { property_id: propertyId } : {} });

// Calendar Import (iCal)
export const getCalendarImports = () => api.get("/calendar/imports");
export const createCalendarImport = (data) => api.post("/calendar/imports", data);
export const deleteCalendarImport = (id) => api.delete(`/calendar/imports/${id}`);
export const syncCalendarImport = (id) => api.post(`/calendar/imports/${id}/sync`);
export const getExternalBookings = () => api.get("/calendar/external-bookings");

// Subscription
export const getSubscriptionPlans = () => api.get("/subscription/plans");
export const getSubscriptionStatus = () => api.get("/subscription/status");
export const createCheckoutSession = (plan) => api.post("/subscription/checkout", { plan });
export const getCheckoutStatus = (sessionId) => api.get(`/subscription/checkout/status/${sessionId}`);

// Dashboard
export const getDashboardStats = (propertyId) => api.get("/dashboard/stats", { params: propertyId ? { property_id: propertyId } : {} });

// Settings
export const getEmailStatus = () => api.get("/settings/email-status");

// Properties
export const getProperties = () => api.get("/properties");
export const getProperty = (id) => api.get(`/properties/${id}`);
export const createProperty = (data) => api.post("/properties", data);
export const updateProperty = (id, data) => api.put(`/properties/${id}`, data);
export const deleteProperty = (id) => api.delete(`/properties/${id}`);
export const setActiveProperty = (id) => api.post(`/properties/${id}/set-active`);

// Team Members
export const getTeamMembers = (propertyId) => api.get("/team-members", { params: propertyId ? { property_id: propertyId } : {} });
export const addTeamMember = (data) => api.post("/team-members", data);
export const removeTeamMember = (id) => api.delete(`/team-members/${id}`);
export const updateTeamMember = (id, data) => api.put(`/team-members/${id}`, data);
export const getMyTeamAccess = () => api.get("/team-members/my-access");

export default api;
