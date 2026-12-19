import { useCallback, useEffect, useRef, useState } from "react";
import { callApi } from "@/lib/api";

const SAVED_KEY = "pitchpulse:last";
const SAVED_MAX_AGE = 6 * 60 * 60 * 1000; // older than this is not worth showing

function readSaved(key) {
  try {
    const saved = JSON.parse(localStorage.getItem(SAVED_KEY));
    if (saved?.key === key && Array.isArray(saved.data?.grounds) && Date.now() - saved.fetchedAt < SAVED_MAX_AGE) return saved;
  } catch {
    // storage blocked or unreadable: just load live
  }
  return null;
}

function writeSaved(key, data, fetchedAt) {
  try {
    localStorage.setItem(SAVED_KEY, JSON.stringify({ key, data, fetchedAt }));
  } catch {
    // storage full or blocked: not needed to work
  }
}

// Fetches ranked grounds for one spot + radius. The last result for the same spot shows at once while the
// new one loads. Refreshing keeps the old data on screen; a new spot or radius never shows another place's data.
export function useGrounds(spot, radius) {
  const [state, setState] = useState({ data: null, loading: false, error: "", fetchedAt: 0, fromCache: false });
  const [nonce, setNonce] = useState(0);
  const loadedKey = useRef("");
  const forceFresh = useRef(false); // set by the Refresh button, used once

  useEffect(() => {
    if (!spot) return;
    const key = `${spot.lat},${spot.lon},${radius}`;
    const controller = new AbortController();
    const unchanged = key === loadedKey.current;
    const saved = unchanged ? null : readSaved(key);
    if (saved) loadedKey.current = key;
    setState((s) => ({
      ...s,
      data: unchanged ? s.data : saved?.data ?? null,
      fetchedAt: saved ? saved.fetchedAt : s.fetchedAt,
      fromCache: unchanged ? s.fromCache : Boolean(saved),
      loading: true,
      error: "",
    }));

    // refresh=1 makes the server skip its cache and fetch OpenAQ and the ground search live
    const params = { lat: spot.lat, lon: spot.lon, radius, ...(forceFresh.current && { refresh: 1 }) };
    forceFresh.current = false;

    callApi(params, controller.signal)
      .then((data) => {
        if (!Array.isArray(data.grounds)) throw new Error("The server sent a reply that could not be read.");
        const fetchedAt = Date.now();
        loadedKey.current = key;
        writeSaved(key, data, fetchedAt);
        setState({ data, loading: false, error: "", fetchedAt, fromCache: false });
      })
      .catch((e) => {
        if (e.name !== "AbortError") setState((s) => ({ ...s, loading: false, error: e.message }));
      });
    return () => controller.abort();
  }, [spot, radius, nonce]);

  const reload = useCallback(() => {
    forceFresh.current = true;
    setNonce((n) => n + 1);
  }, []);
  return { ...state, reload };
}
