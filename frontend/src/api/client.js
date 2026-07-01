import axios from 'axios';

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

const client = axios.create({
  baseURL: API_BASE_URL,
  withCredentials: true, // Crucial for reading and setting HttpOnly refresh_token cookie
  headers: {
    'Content-Type': 'application/json',
  },
});

let inMemoryToken = null;
let refreshSubscribers = [];
let isRefreshing = false;

export const setAuthToken = (token) => {
  inMemoryToken = token;
};

export const clearAuthToken = () => {
  inMemoryToken = null;
};

// Request Interceptor: Attach Bearer token if present
client.interceptors.request.use(
  (config) => {
    if (inMemoryToken) {
      config.headers.Authorization = `Bearer ${inMemoryToken}`;
    }
    return config;
  },
  (error) => Promise.reject(error)
);

// Response Interceptor: Handle 401 token refresh rotation
client.interceptors.response.use(
  (response) => response,
  async (error) => {
    const { config, response } = error;
    const originalRequest = config;

    // Standardized API error handler to flatten simple error messages
    let normalizedError = {
      message: 'Something went wrong. Please try again.',
      code: 'server_error',
      fields: null,
    };

    if (response) {
      const data = response.data;
      if (data && typeof data === 'object') {
        // If the backend returns our preferred custom error shape: { error: { message, code, fields } }
        if (data.error) {
          normalizedError = {
            message: data.error.message || normalizedError.message,
            code: data.error.code || normalizedError.code,
            fields: data.error.fields || null,
          };
        } else {
          // Flatten standard DRF responses: e.g. { detail: "..." } or { email: ["..."] }
          const message = data.detail || data.message || Object.values(data)[0];
          normalizedError = {
            message: Array.isArray(message) ? message[0] : (typeof message === 'string' ? message : normalizedError.message),
            code: response.status === 403 ? 'permission_denied' : 'validation_error',
            fields: data.detail ? null : data,
          };
        }
      }
    }

    error.normalized = normalizedError;

    // Handle token refresh logic on 401 Unauthorized (exclude login/signup refresh calls to avoid infinite loops)
    if (
      response &&
      response.status === 401 &&
      !originalRequest._retry &&
      !originalRequest.url.includes('/auth/login/') &&
      !originalRequest.url.includes('/auth/signup/') &&
      !originalRequest.url.includes('/auth/token/refresh/')
    ) {
      originalRequest._retry = true;

      if (!isRefreshing) {
        isRefreshing = true;

        try {
          // Attempt refresh using HttpOnly cookie
          const res = await axios.post(
            `${API_BASE_URL}/api/v1/auth/token/refresh/`,
            {},
            { withCredentials: true }
          );

          const { access } = res.data;
          setAuthToken(access);

          // Retry all paused requests
          isRefreshing = false;
          onRefreshed(access);
          refreshSubscribers = [];

          return client(originalRequest);
        } catch (refreshErr) {
          isRefreshing = false;
          clearAuthToken();
          // Notify listeners about refresh failure
          window.dispatchEvent(new Event('auth-expired'));
          return Promise.reject(refreshErr);
        }
      }

      // If already refreshing, queue the request
      return new Promise((resolve) => {
        subscribeTokenRefresh((token) => {
          originalRequest.headers.Authorization = `Bearer ${token}`;
          resolve(client(originalRequest));
        });
      });
    }

    return Promise.reject(error);
  }
);

function subscribeTokenRefresh(cb) {
  refreshSubscribers.push(cb);
}

function onRefreshed(token) {
  refreshSubscribers.forEach((cb) => cb(token));
}

export default client;
