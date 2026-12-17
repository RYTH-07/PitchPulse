import { useCallback, useEffect, useState } from "react";

const API_URL = import.meta.env.VITE_API_URL || "/results.json";
const IS_SAMPLE = !import.meta.env.VITE_API_URL;

export function useReadings() {
  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  const loadReadings = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const res = await fetch(API_URL, { cache: "no-store" });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const json = await res.json();
      setData(json);
    } catch {
      setError("Could not load readings. Check VITE_API_URL or run backend/run_local.py.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadReadings();
  }, [loadReadings]);

  return { data, error, loading, refresh: loadReadings, isSample: IS_SAMPLE };
}
