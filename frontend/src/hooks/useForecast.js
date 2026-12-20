import { useCallback, useEffect, useState } from "react";
import { callApi } from "@/lib/api";

// Hourly forecast and best windows for one place. The server returns every activity profile at once,
// so switching profile needs no new request. Forecast trouble never blocks the live readings.
export function useForecast(lat, lon, anchor) {
  const [state, setState] = useState({ data: null, loading: false, error: "" });
  const [nonce, setNonce] = useState(0);
  const valid = Number.isFinite(lat) && Number.isFinite(lon);
  const live = Number.isFinite(anchor) ? Math.round(anchor) : null; // live station reading, scales the forecast to this ground
  const key = valid ? `${lat.toFixed(2)},${lon.toFixed(2)},${live}` : "";

  useEffect(() => {
    if (!key) return;
    const controller = new AbortController();
    setState((s) => ({ data: s.data?.key === key ? s.data : null, loading: true, error: "" }));
    callApi({ forecast: 1, lat, lon, ...(live !== null && { anchor: live }) }, controller.signal)
      .then((data) => {
        if (!Array.isArray(data.hours) || !data.profiles) {
          throw new Error(
            Array.isArray(data.grounds)
              ? "The server is running an older version without the forecast. Run the updated backend (python backend/run_local.py and remove VITE_API_URL from frontend/.env.local), or redeploy it with sam build and sam deploy."
              : "The forecast reply could not be read."
          );
        }
        setState({ data: { ...data, key }, loading: false, error: "" });
      })
      .catch((e) => {
        if (e.name !== "AbortError") setState((s) => ({ ...s, loading: false, error: e.message }));
      });
    return () => controller.abort();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [key, nonce]);

  const retry = useCallback(() => setNonce((n) => n + 1), []);
  return { ...state, retry };
}
