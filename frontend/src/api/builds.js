import { API_BASE } from "./base.js";

async function parseError(response) {
  try {
    const payload = await response.json();
    const detail = payload?.detail;
    if (response.status === 429 && detail?.unlocks_at) {
      const unlock = new Date(detail.unlocks_at);
      if (!Number.isNaN(unlock.getTime())) {
        return `YOUI build limit reached. You can start another build after ${unlock.toLocaleString()}.`;
      }
    }
    if (typeof detail === "string") return detail;
    if (typeof detail === "object") {
      return detail?.error?.message || detail?.message || JSON.stringify(detail);
    }
    return `Request failed (${response.status})`;
  } catch {
    return `Request failed (HTTP ${response.status}). Check the backend terminal for details.`;
  }
}

async function postBuildStep(path, step) {
  let res;
  try {
    res = await fetch(`${API_BASE}${path}`, { method: "POST", credentials: "include" });
  } catch (err) {
    throw new Error(`${step}: no response was readable from ${API_BASE}. Check the backend terminal.`, { cause: err });
  }
  if (!res.ok) throw new Error(`${step}: ${await parseError(res)}`);
  return res.json();
}

export function approveSpec(conversationId, specId) {
  return postBuildStep(`/conversations/${conversationId}/specs/${specId}/approve`, "Spec approval");
}

export async function getBuild(conversationId) {
  const res = await fetch(`${API_BASE}/conversations/${conversationId}/builds`, {
    credentials: "include",
  });
  if (!res.ok) throw new Error(await parseError(res));
  return res.json();
}

export function startBuild(conversationId) {
  return postBuildStep(`/conversations/${conversationId}/builds`, "Agent 2 build");
}

export async function editBuild(conversationId, editInstruction) {
  const res = await fetch(`${API_BASE}/conversations/${conversationId}/edits`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    credentials: "include",
    body: JSON.stringify({ edit_instruction: editInstruction }),
  });
  if (!res.ok) throw new Error(await parseError(res));
  return res.json();
}

export async function revertBuild(conversationId) {
  const res = await fetch(`${API_BASE}/conversations/${conversationId}/builds/revert`, {
    method: "POST",
    credentials: "include",
  });
  if (!res.ok) throw new Error(await parseError(res));
  return res.json();
}

export function getDownloadZipUrl(conversationId) {
  return `${API_BASE}/conversations/${conversationId}/download`;
}
