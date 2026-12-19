// Lets any "Map" button ask the one map on the page to show a ground.
export const MAP_ENABLED = Boolean(import.meta.env.VITE_LOCATION_API_KEY);

let pending = null; // set when the map has not been loaded yet
const listeners = new Set();

export function focusGround(name) {
  pending = name;
  document.getElementById("map")?.scrollIntoView({ behavior: "smooth", block: "start" });
  listeners.forEach((fn) => fn(name));
}

export const takePending = () => {
  const name = pending;
  pending = null;
  return name;
};

export function onMapFocus(fn) {
  listeners.add(fn);
  return () => listeners.delete(fn);
}
