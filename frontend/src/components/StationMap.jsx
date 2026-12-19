import { useEffect, useMemo, useRef, useState } from "react";
import maplibregl from "maplibre-gl";
import "maplibre-gl/dist/maplibre-gl.css";
import { bandColor, formatAge, formatKm, splitName } from "@/lib/air";
import { onMapFocus, takePending } from "@/lib/mapFocus";

const KEY = import.meta.env.VITE_LOCATION_API_KEY;
const REGION = import.meta.env.VITE_LOCATION_REGION || "ap-south-1";
const STYLE = `https://maps.geo.${REGION}.amazonaws.com/v2/styles/Standard/descriptor?key=${KEY}&color-scheme=Dark`;

const point = (lon, lat, properties) => ({ type: "Feature", geometry: { type: "Point", coordinates: [lon, lat] }, properties });

function buildData(grounds) {
  const groundPoints = [];
  const stations = new Map();
  const links = [];
  for (const g of grounds) {
    if (!Number.isFinite(g.lat) || !Number.isFinite(g.lon)) continue;
    groundPoints.push(point(g.lon, g.lat, {
      kind: "ground", name: g.ground, color: g.usable ? bandColor(g.category) : bandColor(null),
      pm25: g.usable ? g.pm25 : null, distanceKm: g.distanceKm ?? null, age: g.age ?? null, station: g.stationName ?? null,
    }));
    if (g.usable && Number.isFinite(g.stationLat) && Number.isFinite(g.stationLon)) {
      stations.set(g.stationId ?? g.stationName, point(g.stationLon, g.stationLat, { kind: "station", name: g.stationName }));
      links.push({ type: "Feature", properties: {}, geometry: { type: "LineString", coordinates: [[g.lon, g.lat], [g.stationLon, g.stationLat]] } });
    }
  }
  const collection = (features) => ({ type: "FeatureCollection", features });
  return { grounds: collection(groundPoints), stations: collection([...stations.values()]), links: collection(links) };
}

// Names come from outside, so the popup is built with textContent and never as HTML.
function popupNode(p) {
  const root = document.createElement("div");
  const title = document.createElement("strong");
  title.textContent = p.kind === "station" ? `Station: ${p.name}` : splitName({ ground: p.name }).title;
  root.append(title);
  if (p.kind === "ground") {
    const line = document.createElement("div");
    line.textContent = p.pm25 === null || p.pm25 === undefined || p.pm25 === "null"
      ? "Not enough data"
      : `${p.pm25} µg/m³ · ${formatKm(Number(p.distanceKm))} to station · ${formatAge(Number(p.age))}`;
    root.append(line);
  }
  return root;
}

export default function StationMap({ grounds }) {
  const box = useRef(null);
  const map = useRef(null);
  const popup = useRef(null);
  const latest = useRef(null);
  const [ready, setReady] = useState(false);
  const [failed, setFailed] = useState(false);
  const data = useMemo(() => buildData(grounds), [grounds]);
  latest.current = data;

  const show = (feature) => {
    popup.current?.remove();
    popup.current = new maplibregl.Popup({ offset: 14, closeButton: false })
      .setLngLat(feature.geometry.coordinates)
      .setDOMContent(popupNode(feature.properties))
      .addTo(map.current);
  };

  useEffect(() => {
    const instance = new maplibregl.Map({
      container: box.current, style: STYLE, center: [78.9, 22.5], zoom: 3.5,
      cooperativeGestures: true, // one finger scrolls the page, two move the map
      attributionControl: false,
    });
    map.current = instance;
    instance.addControl(new maplibregl.AttributionControl({ compact: true }));
    instance.addControl(new maplibregl.NavigationControl({ showCompass: false }), "top-right");
    instance.on("error", (event) => {
      if (!instance.isStyleLoaded()) setFailed(true); // a wrong key or blocked referrer fails here
      console.warn("Map error:", event.error?.message);
    });
    instance.on("load", () => {
      const d = latest.current;
      instance.addSource("links", { type: "geojson", data: d.links });
      instance.addSource("stations", { type: "geojson", data: d.stations });
      instance.addSource("grounds", { type: "geojson", data: d.grounds });
      instance.addLayer({ id: "links", type: "line", source: "links", paint: { "line-color": "#94a3b8", "line-width": 1.5, "line-dasharray": [2, 2] } });
      instance.addLayer({ id: "stations", type: "circle", source: "stations", paint: { "circle-radius": 9, "circle-color": "rgba(0,0,0,0)", "circle-stroke-color": "#ffffff", "circle-stroke-width": 2 } });
      instance.addLayer({ id: "grounds", type: "circle", source: "grounds", paint: { "circle-radius": 7, "circle-color": ["get", "color"], "circle-stroke-color": "#0a100e", "circle-stroke-width": 2 } });
      for (const layer of ["grounds", "stations"]) {
        instance.on("click", layer, (event) => show(event.features[0]));
        instance.on("mouseenter", layer, () => (instance.getCanvas().style.cursor = "pointer"));
        instance.on("mouseleave", layer, () => (instance.getCanvas().style.cursor = ""));
      }
      setReady(true);
    });
    return () => {
      instance.remove();
      map.current = null;
    };
  }, []);

  // New data: update the layers and frame everything
  useEffect(() => {
    if (!ready) return;
    for (const name of ["links", "stations", "grounds"]) map.current.getSource(name).setData(data[name]);
    const bounds = new maplibregl.LngLatBounds();
    [...data.grounds.features, ...data.stations.features].forEach((f) => bounds.extend(f.geometry.coordinates));
    if (!bounds.isEmpty()) map.current.fitBounds(bounds, { padding: 48, maxZoom: 14, duration: 0 });
  }, [data, ready]);

  // "Map" buttons on the cards
  useEffect(() => {
    if (!ready) return;
    const go = (name) => {
      const feature = latest.current.grounds.features.find((f) => f.properties.name === name);
      if (!feature) return;
      map.current.flyTo({ center: feature.geometry.coordinates, zoom: 14 });
      show(feature);
    };
    const waiting = takePending();
    if (waiting) go(waiting);
    return onMapFocus(go);
  }, [ready]);

  return (
    <div>
      <div className="relative h-80 overflow-hidden rounded-lg bg-white/[0.04]">
        <div ref={box} className="size-full" />
        {failed && (
          <p role="alert" className="absolute inset-0 grid place-items-center p-4 text-center text-sm text-muted-foreground">
            The map could not load. Check the Amazon Location key and its allowed websites.
          </p>
        )}
      </div>
    </div>
  );
}
