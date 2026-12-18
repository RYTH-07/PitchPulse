import { useCallback, useRef, useState } from "react";
import { callApi } from "@/lib/api";

export function usePlaceSearch() {
  const [matches, setMatches] = useState(null); // null = not searched yet
  const [searching, setSearching] = useState(false);
  const [error, setError] = useState("");
  const current = useRef(null);

  const run = useCallback(async (text) => {
    const q = text.trim();
    if (q.length < 2) {
      setError("Enter at least 2 characters.");
      return;
    }
    current.current?.abort();
    const controller = (current.current = new AbortController());
    setSearching(true);
    setError("");
    try {
      const body = await callApi({ q }, controller.signal);
      if (!Array.isArray(body.places)) throw new Error("The server sent a reply that could not be read.");
      setMatches(body.places);
    } catch (e) {
      if (e.name === "AbortError") return;
      setMatches(null);
      setError(e.message);
    } finally {
      if (current.current === controller) setSearching(false);
    }
  }, []);

  const clear = useCallback(() => {
    current.current?.abort();
    setMatches(null);
    setError("");
    setSearching(false);
  }, []);

  return { matches, searching, error, run, clear };
}
