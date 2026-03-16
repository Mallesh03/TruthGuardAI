const API_BASE = import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000/api/v1";
const VERIFY_TIMEOUT_MS = 300000;

async function fetchWithTimeout(url, options = {}, timeoutMs = VERIFY_TIMEOUT_MS) {
  const controller = new AbortController();
  const timeoutId = setTimeout(() => controller.abort(), timeoutMs);
  try {
    return await fetch(url, { ...options, signal: controller.signal });
  } catch (error) {
    if (error?.name === "AbortError") {
      throw new Error("Request timed out. Please try again.");
    }
    throw error;
  } finally {
    clearTimeout(timeoutId);
  }
}

export async function checkHealth() {
  const response = await fetchWithTimeout(`${API_BASE}/health`, {}, 10000);
  if (!response.ok) {
    throw new Error("Health check failed");
  }
  return response.json();
}

export async function verifyText(text) {
  const response = await fetchWithTimeout(`${API_BASE}/verify`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ text }),
  });
  if (!response.ok) {
    const payload = await safeJson(response);
    throw new Error(payload?.detail || "Text verification failed");
  }
  return response.json();
}

export async function verifyUpload(file) {
  const formData = new FormData();
  formData.append("file", file);
  const response = await fetchWithTimeout(`${API_BASE}/verify/upload`, {
    method: "POST",
    body: formData,
  }, 90000);
  if (!response.ok) {
    const payload = await safeJson(response);
    throw new Error(payload?.detail || "Upload verification failed");
  }
  return response.json();
}

export async function getHistory(limit = 20) {
  const response = await fetchWithTimeout(`${API_BASE}/history?limit=${limit}`, {}, 10000);
  if (!response.ok) {
    throw new Error("Failed to load history");
  }
  return response.json();
}

export async function clearHistory() {
  const response = await fetchWithTimeout(`${API_BASE}/history`, { method: "DELETE" }, 10000);
  if (!response.ok) {
    throw new Error("Failed to clear history");
  }
  return response.json();
}

async function safeJson(response) {
  try {
    return await response.json();
  } catch {
    return null;
  }
}
