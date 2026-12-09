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
    const detail = payload?.detail?.error || payload?.error || payload;
    return detail?.message || detail?.detail || `Request failed (${response.status})`;
  } catch {
    return `Request failed (${response.status})`;
  }
}

export async function listConversations() {
  const res = await fetch(`${API_BASE}/conversations`, {
    headers: getAuthHeaders(),
    credentials: "include",
  });
  if (!res.ok) throw new Error(await parseError(res));
  return res.json();
}

export async function createConversation(title = "New Design Chat") {
  const res = await fetch(`${API_BASE}/conversations`, {
    method: "POST",
    headers: getAuthHeaders({ "Content-Type": "application/json" }),
    credentials: "include",
    body: JSON.stringify({ title }),
  });
  if (!res.ok) throw new Error(await parseError(res));
  return res.json();
}

export async function getConversation(conversationId) {
  const res = await fetch(`${API_BASE}/conversations/${conversationId}`, {
    headers: getAuthHeaders(),
    credentials: "include",
  });
  if (!res.ok) throw new Error(await parseError(res));
  return res.json();
}

export async function renameConversation(conversationId, title) {
  const res = await fetch(`${API_BASE}/conversations/${conversationId}`, {
    method: "PATCH",
    headers: getAuthHeaders({ "Content-Type": "application/json" }),
    credentials: "include",
    body: JSON.stringify({ title }),
  });
  if (!res.ok) throw new Error(await parseError(res));
  return res.json();
}

export async function deleteConversation(conversationId) {
  const res = await fetch(`${API_BASE}/conversations/${conversationId}`, {
    method: "DELETE",
    headers: getAuthHeaders(),
    credentials: "include",
  });
  if (!res.ok) throw new Error(await parseError(res));
  return res.json();
}

export async function streamMessage(conversationId, message, onEvent, signal) {
  const res = await fetch(`${API_BASE}/conversations/${conversationId}/messages`, {
    method: "POST",
    headers: getAuthHeaders({ "Content-Type": "application/json" }),
    credentials: "include",
    body: JSON.stringify({ message }),
    signal,
  });

  if (!res.ok) {
    throw new Error(await parseError(res));
  }
  if (!res.body) {
    throw new Error("Streaming response body is unavailable.");
  }

  const reader = res.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";

  while (true) {
    const { value, done } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });
    const lines = buffer.split("\n");
    buffer = lines.pop() ?? "";
    for (const line of lines) {
      const trimmed = line.trim();
      if (!trimmed) continue;
      onEvent(JSON.parse(trimmed));
    }
  }

  if (buffer.trim()) {
    onEvent(JSON.parse(buffer.trim()));
  }
}

export function getSpecExportUrl(specId, format) {
  return `${API_BASE}/specs/${specId}?format=${format}`;
}

export async function saveConversationToGoogleDocs(conversationId) {
  const res = await fetch(`${API_BASE}/conversations/${conversationId}/export/google-docs`, {
    method: "POST",
    headers: getAuthHeaders(),
    credentials: "include",
  });
  if (!res.ok) throw new Error(await parseError(res));
  return res.json();
}
