import L from "leaflet";
import "leaflet/dist/leaflet.css";
import { CircleMarker, MapContainer, Popup, TileLayer } from "react-leaflet";
import { getPm25Status } from "@/lib/airQuality";

export function StationMap({ grounds }) {
  const points = grounds.filter(
    (g) => Number.isFinite(g.reading?.lat) && Number.isFinite(g.reading?.lon)
  );
  if (points.length === 0) return null;

  const bounds = points.map((g) => [g.reading.lat, g.reading.lon]);

  return (
    <section id="map" className="scroll-mt-20 glass rounded-2xl p-5">
      <h2 className="text-lg font-semibold">Air-quality stations</h2>
      <p className="text-xs text-muted-foreground">
        Pins mark the monitoring stations, not the grounds. Tap a pin for details.
      </p>
      <div className="isolate mt-4 h-80 overflow-hidden rounded-lg">
        <MapContainer
          key={bounds.join("|")}
          bounds={bounds}
          boundsOptions={{ padding: [40, 40], maxZoom: 13 }}
          scrollWheelZoom={false}
          dragging={!L.Browser.mobile} // lets phones scroll past the map
          className="h-full w-full"
        >
          <TileLayer
            attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
            url="https://tile.openstreetmap.org/{z}/{x}/{y}.png"
          />
          {points.map((g) => (
            <CircleMarker
              key={g.ground}
              center={[g.reading.lat, g.reading.lon]}
              radius={11}
              pathOptions={{
                color: "#0d1110",
                weight: 3,
                fillColor: getPm25Status(g.reading.pm25).color,
                fillOpacity: 1,
              }}
            >
              <Popup>
                <strong>{g.reading.stationName}</strong>
                <br />
                Used for {g.ground}: {g.reading.pm25 ?? "—"} µg/m³
              </Popup>
            </CircleMarker>
          ))}
        </MapContainer>
      </div>
    </section>
  );
}
