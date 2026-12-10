const API_BASE = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";

function getAuthHeaders(extra = {}) {
  try {
    const raw = localStorage.getItem("youi_user");
    const parsed = raw ? JSON.parse(raw) : null;
    if (parsed?.email) {
      return { ...extra, "X-User-Id": parsed.email };
    }
  } catch {
    // ignore invalid storage
  }
  return extra;
}

async function parseError(response) {
  try {
    const payload = await response.json();
    const detail = payload?.detail;
    if (typeof detail === "string") return detail;
    if (typeof detail === "object") {
      return detail?.error?.message || detail?.message || JSON.stringify(detail);
    }
    return `Request failed (${response.status})`;
  } catch {
    return `Request failed (${response.status})`;
  }
}

export async function approveSpec(conversationId, specId) {
  const res = await fetch(`${API_BASE}/conversations/${conversationId}/specs/${specId}/approve`, {
    method: "POST",
    headers: getAuthHeaders(),
    credentials: "include",
  });
  if (!res.ok) throw new Error(await parseError(res));
  return res.json();
}

export async function getBuild(conversationId) {
  const res = await fetch(`${API_BASE}/conversations/${conversationId}/builds`, {
    headers: getAuthHeaders(),
    credentials: "include",
  });
  if (!res.ok) throw new Error(await parseError(res));
  return res.json();
}

export async function startBuild(conversationId) {
  const res = await fetch(`${API_BASE}/conversations/${conversationId}/builds`, {
    method: "POST",
    headers: getAuthHeaders(),
    credentials: "include",
  });
  if (!res.ok) throw new Error(await parseError(res));
  return res.json();
}

export async function editBuild(conversationId, editInstruction) {
  const res = await fetch(`${API_BASE}/conversations/${conversationId}/edits`, {
    method: "POST",
    headers: getAuthHeaders({ "Content-Type": "application/json" }),
    credentials: "include",
    body: JSON.stringify({ edit_instruction: editInstruction }),
  });
  if (!res.ok) throw new Error(await parseError(res));
  return res.json();
}

export async function revertBuild(conversationId) {
  const res = await fetch(`${API_BASE}/conversations/${conversationId}/builds/revert`, {
    method: "POST",
    headers: getAuthHeaders(),
    credentials: "include",
  });
  if (!res.ok) throw new Error(await parseError(res));
  return res.json();
}

export function getDownloadZipUrl(conversationId) {
  return `${API_BASE}/conversations/${conversationId}/download`;
}
