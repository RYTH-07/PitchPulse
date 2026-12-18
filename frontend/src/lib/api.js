// VITE_API_URL is the deployed Lambda URL. Without it, "/api" goes through the Vite
// dev proxy to `python backend/run_local.py` on port 8000 (real readings, run locally).
const BASE = import.meta.env.VITE_API_URL || "/api";
export const IS_LIVE = Boolean(import.meta.env.VITE_API_URL);

export async function callApi(params, signal) {
  const url = new URL(BASE, window.location.href);
  url.search = new URLSearchParams(params).toString();

  let res;
  try {
    res = await fetch(url, { signal });
  } catch (error) {
    if (error.name === "AbortError") throw error;
    throw new Error("Could not reach the server. Check your connection and try again.");
  }
  const body = await res.json().catch(() => null);
  if (!res.ok) throw new Error(body?.error || `The server answered with an error (${res.status}).`);
  if (!body) throw new Error("The server sent a reply that could not be read.");
  return body;
}
