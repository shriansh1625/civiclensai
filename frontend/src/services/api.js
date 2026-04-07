/**
 * CivicLens AI — API Service Layer
 * Handles all HTTP requests to the FastAPI backend.
 */

import axios from 'axios';

const API_BASE = (import.meta.env.VITE_API_BASE_URL || '/api').replace(/\/$/, '');

const api = axios.create({
  baseURL: API_BASE,
  headers: { 'Content-Type': 'application/json' },
});

// Attach JWT token to every request
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('civiclens_token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// Handle 401 errors
api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      localStorage.removeItem('civiclens_token');
      localStorage.removeItem('civiclens_user');
      window.location.href = '/login';
    }
    return Promise.reject(error);
  }
);

// ── Auth ──────────────────────────────────────────
export const authAPI = {
  register: (data) => api.post('/auth/register', data),
  login: (data) => api.post('/auth/login', data),
  getMe: () => api.get('/auth/me'),
  getPreferences: () => api.get('/auth/preferences'),
  addPreference: (data) => api.post('/auth/preferences', data),
};

// ── Dashboard ────────────────────────────────────
export const dashboardAPI = {
  getDashboard: () => api.get('/dashboard'),
  getWhatsRelevant: () => api.get('/whats-relevant'),
  getActionQueue: (limit = 8) => api.get('/action-queue', { params: { limit } }),
};

export const systemAPI = {
  health: () => api.get('/health'),
};

// ── Schemes ──────────────────────────────────────
export const schemesAPI = {
  getSchemes: (params) => api.get('/schemes', { params }),
  getSchemeDetail: (id) => api.get(`/schemes/${id}`),
  getUpdates: (limit = 20) => api.get('/updates', { params: { limit } }),
};

// ── Alerts ───────────────────────────────────────
export const alertsAPI = {
  getAlerts: (params = {}) => {
    const normalized = typeof params === 'boolean' ? { unread_only: params } : params;
    return api.get('/alerts', { params: normalized });
  },
  getSummary: () => api.get('/alerts/summary'),
  getDeadlineRadar: (limit = 10) => api.get('/alerts/deadline-radar', { params: { limit } }),
  markRead: (id) => api.put(`/alerts/${id}/read`),
  markAllRead: () => api.put('/alerts/read-all'),
  getCount: () => api.get('/alerts/count'),
};

// ── AI Chat ──────────────────────────────────────
export const chatAPI = {
  ask: (question, context = null) => api.post('/ask', { question, context }),
  summarize: (text) => api.post('/summarize', { text }),
};

// ── Admin ────────────────────────────────────────
export const adminAPI = {
  getCrawlSources: () => api.get('/admin/crawl-sources'),
  addCrawlSource: (data) => api.post('/admin/crawl-sources', data),
  toggleSource: (id) => api.put(`/admin/crawl-sources/${id}/toggle`),
  deleteSource: (id) => api.delete(`/admin/crawl-sources/${id}`),
  triggerCrawl: () => api.post('/admin/trigger-crawl'),
  getCrawlStats: () => api.get('/admin/crawl-stats'),
  getAgentStatus: () => api.get('/admin/agent-status'),
};

// ── Document Validation ──────────────────────────
export const validateAPI = {
  photo: (file) => {
    const fd = new FormData(); fd.append('file', file);
    return api.post('/validate/photo', fd, { headers: { 'Content-Type': 'multipart/form-data' } });
  },
  signature: (file) => {
    const fd = new FormData(); fd.append('file', file);
    return api.post('/validate/signature', fd, { headers: { 'Content-Type': 'multipart/form-data' } });
  },
  pdf: (file) => {
    const fd = new FormData(); fd.append('file', file);
    return api.post('/validate/pdf', fd, { headers: { 'Content-Type': 'multipart/form-data' } });
  },
};

// ── Scheme Tracking & Notifications ──────────────
export const trackingAPI = {
  subscribe: (schemeId) => api.post(`/subscribe/${schemeId}`),
  unsubscribe: (schemeId) => api.delete(`/subscribe/${schemeId}`),
  getSubscriptions: () => api.get('/subscriptions'),
  getSubscriptionInsights: () => api.get('/subscriptions/insights'),
  getRecommendations: (limit = 5) => api.get('/subscriptions/recommendations', { params: { limit } }),
  autoTrackRecommendations: (limit = 3) => api.post('/subscriptions/auto-track', null, { params: { limit } }),
  getDailyDiscoveries: (limit = 5, refresh = false) => api.get('/daily-discoveries', { params: { limit, refresh } }),
  getNotifications: (unreadOnly = false, limit = 50) =>
    api.get('/notifications', { params: { unread_only: unreadOnly, limit } }),
  getNotificationCount: () => api.get('/notifications/count'),
  markNotificationRead: (id) => api.put(`/notifications/${id}/read`),
  markAllNotificationsRead: () => api.put('/notifications/read-all'),
  registerPush: (data) => api.post('/push/subscribe', data),
  unregisterPush: () => api.delete('/push/subscribe'),
};

export default api;
