import axios from 'axios';
import { useAuthStore } from '../store/authStore';

export function getApiBaseUrl(): string {
  let url = (process.env.NEXT_PUBLIC_API_URL || '').trim();
  if (!url) {
    return 'http://localhost:8000/api/v1';
  }
  // Strip trailing slashes
  url = url.replace(/\/+$/, '');
  // If user provided base domain without /api/v1 or /api, append /api/v1
  if (!url.endsWith('/api/v1') && !url.endsWith('/api')) {
    url = `${url}/api/v1`;
  }
  return url;
}

const API_BASE_URL = getApiBaseUrl();

const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json',
  },
});

export function getApiErrorMessage(err: unknown, fallback = 'Request failed. Please try again.'): string {
  if (axios.isCancel(err)) return 'Request cancelled.';
  if (axios.isAxiosError(err)) {
    if (err.code === 'ECONNABORTED') return 'Request timed out. Please check your connection and retry.';
    if (!err.response) return 'Backend server is unavailable. Please ensure the API server is running.';
    const detail = (err.response.data as { detail?: unknown })?.detail;
    if (typeof detail === 'string' && detail.trim()) return detail;
    if (err.response.status === 401) return 'Session expired. Please sign in again.';
    if (err.response.status === 403) return 'You do not have permission to perform this action.';
    if (err.response.status === 404) return 'Requested resource was not found.';
  }
  return fallback;
}

let demoSessionPromise: Promise<string | null> | null = null;

async function ensureDemoSession(forceRefresh = false): Promise<string | null> {
  if (typeof window === 'undefined') return null;

  if (demoSessionPromise) {
    return demoSessionPromise;
  }

  if (!forceRefresh) {
    const existing = useAuthStore.getState().token || localStorage.getItem('token');
    if (existing) return existing;
  }

  demoSessionPromise = axios
    .get(`${API_BASE_URL}/auth/demo`)
    .then((res) => {
      const token = res.data?.access_token || res.data?.token || null;
      const refreshToken = res.data?.refresh_token || null;
      if (token && res.data?.user) {
        useAuthStore.getState().setAuth(res.data.user, token, refreshToken);
      }
      return token;
    })
    .catch(() => null)
    .finally(() => {
      demoSessionPromise = null;
    });

  return demoSessionPromise;
}

async function tryRefreshToken(): Promise<string | null> {
  if (typeof window === 'undefined') return null;
  const refresh = useAuthStore.getState().refreshToken || localStorage.getItem('refresh_token');
  if (!refresh) return null;
  try {
    const res = await axios.post(`${API_BASE_URL}/auth/refresh`, { refresh_token: refresh });
    const token = res.data?.access_token || null;
    const nextRefresh = res.data?.refresh_token || refresh;
    if (token && res.data?.user) {
      useAuthStore.getState().setAuth(res.data.user, token, nextRefresh);
      return token;
    }
    return null;
  } catch {
    return null;
  }
}

export async function getValidAuthToken(): Promise<string | null> {
  let token =
    useAuthStore.getState().token ||
    (typeof window !== 'undefined' ? localStorage.getItem('token') : null);

  if (!token && typeof window !== 'undefined') {
    token = await ensureDemoSession();
  }
  return token;
}

// Request interceptor: guarantee a valid JWT token before protected API calls fire
api.interceptors.request.use(async (config) => {
  const token = await getValidAuthToken();
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// Response interceptor: transparently refresh stale/expired tokens on 401 and retry once
api.interceptors.response.use(
  (response) => response,
  async (error) => {
    const originalRequest = error.config;
    if (error.response?.status === 401 && originalRequest && !originalRequest._retry) {
      originalRequest._retry = true;
      const freshToken = (await tryRefreshToken()) || (await ensureDemoSession(true));
      if (freshToken) {
        originalRequest.headers.Authorization = `Bearer ${freshToken}`;
        return api(originalRequest);
      }
    }
    return Promise.reject(error);
  }
);

export default api;
