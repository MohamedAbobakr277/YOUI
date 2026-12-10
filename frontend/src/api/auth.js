const apiUrl = new URL(import.meta.env.VITE_API_URL || "http://127.0.0.1:8000", window.location.origin);
const loopbackHosts = new Set(["localhost", "127.0.0.1", "[::1]"]);
// SameSite=Lax cookies need the same site even when Vite and FastAPI use different ports.
if (loopbackHosts.has(apiUrl.hostname) && loopbackHosts.has(window.location.hostname)) {
  apiUrl.hostname = window.location.hostname;
}
const API_BASE_URL = apiUrl.href.replace(/\/$/, "");

function getCookie(name) {
  const match = document.cookie.match(new RegExp(`(^| )${name}=([^;]+)`));
  return match ? decodeURIComponent(match[2]) : "";
}

async function apiRequest(url, options = {}) {
  const isFormData = options.body instanceof FormData;
  const headers = {
    ...(options.headers || {}),
  };

  if (!isFormData) {
    headers["Content-Type"] = "application/json";
  }

  // Add CSRF token for state-changing requests
  if (options.method === "POST" || options.method === "PUT" || options.method === "PATCH" || options.method === "DELETE") {
    const csrfToken = getCookie("youi_csrf_token");
    if (csrfToken) {
      headers["X-CSRF-Token"] = csrfToken;
    }
  }

  const response = await fetch(`${API_BASE_URL}${url}`, {
    ...options,
    credentials: "include",
    headers,
  });

  if (!response.ok) {
    const errorData = await response.json().catch(() => ({ error: { code: "UNKNOWN_ERROR", message: "An unknown error occurred" } }));
    throw { ...errorData, status: response.status };
  }

  return response.json();
}

export const authApi = {
  register: async (email, password) => {
    return apiRequest("/auth/register", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    });
  },

  login: async (email, password) => {
    return apiRequest("/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    });
  },

  logout: async () => {
    return apiRequest("/auth/logout", {
      method: "POST",
    });
  },

  getMe: async () => {
    return apiRequest("/auth/me", {
      method: "GET",
    });
  },
};

export default authApi;
