const apiUrl = new URL(import.meta.env.VITE_API_URL || "http://127.0.0.1:8000", window.location.origin);
const loopbackHosts = new Set(["localhost", "127.0.0.1", "[::1]"]);
// SameSite=Lax cookies need the same site even when Vite and FastAPI use different ports.
if (loopbackHosts.has(apiUrl.hostname) && loopbackHosts.has(window.location.hostname)) {
  apiUrl.hostname = window.location.hostname;
}
export const API_BASE = apiUrl.href.replace(/\/$/, "");
