import { useCallback, useEffect, useState } from "react";

const API_URL = import.meta.env.VITE_API_URL || "/results.json";
const IS_SAMPLE = !import.meta.env.VITE_API_URL;

export function useReadings() {
  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const [now, setNow] = useState(Date.now());

  const refresh = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const res = await fetch(API_URL, { cache: "no-store" });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      setData(await res.json());
    } catch {
      setError("Could not load readings. Check VITE_API_URL or run backend/run_local.py.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    refresh();
  }, [refresh]);

  // Re-render every minute so reading ages stay accurate
  useEffect(() => {
    const timer = setInterval(() => setNow(Date.now()), 60000);
    return () => clearInterval(timer);
  }, []);

  return { data, error, loading, now, refresh, isSample: IS_SAMPLE };
}
