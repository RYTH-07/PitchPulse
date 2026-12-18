import { useSyncExternalStore } from "react";

// Phones and Save-Data connections skip the heavy effects (blur fades, glowing borders, counting numbers).
const QUERY = "(max-width: 767px)";
const subscribe = (notify) => {
  const query = window.matchMedia(QUERY);
  query.addEventListener("change", notify);
  return () => query.removeEventListener("change", notify);
};
const snapshot = () => window.matchMedia(QUERY).matches || Boolean(navigator.connection?.saveData);

export const useLightMotion = () => useSyncExternalStore(subscribe, snapshot, () => false);
