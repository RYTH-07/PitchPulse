import { useEffect, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import "./style.css";

const API = import.meta.env.VITE_API_URL || "/api";
const RADII = [2, 5, 10, 15];

async function call(params, signal) {
  const url = new URL(API, window.location.href);
  url.search = new URLSearchParams(params);
  const res = await fetch(url, { signal });
  const body = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(body.error || "Could not reach the server. Try again.");
  return body;
}

const ago = (m) => (m < 60 ? `${m} min ago` : `${Math.floor(m / 60)} h ${m % 60} min ago`);
const when = (g) => `${ago(g.ageMinutes)} (${new Date(g.lastReported).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })})`;
const source = (g) => (g.onSite ? "Station at the ground" : "Estimate from a nearby station");
const slug = (c) => (c || "none").replaceAll(" ", "-");

const ROWS = [
  ["PM2.5", (g) => (g.pm25 == null ? "No data" : `${g.pm25} µg/m³`)],
  ["Category", (g) => g.category || "Unknown"],
  ["Confidence", (g) => g.confidence],
  ["Station", (g) => g.stationName || "None"],
  ["Station to ground", (g) => (g.distanceKm == null ? "n/a" : `${g.distanceKm} km`)],
  ["Last reported", (g) => (g.ageMinutes == null ? "n/a" : ago(g.ageMinutes))],
  ["From you", (g) => `${g.fromYouKm} km`],
];

function App() {
  const [spot, setSpot] = useState(null); // {lat, lon, mine}
  const [radius, setRadius] = useState(5);
  const [data, setData] = useState(null);
  const [status, setStatus] = useState("locating");
  const [message, setMessage] = useState("");
  const [query, setQuery] = useState("");
  const [matches, setMatches] = useState(null);
  const [picked, setPicked] = useState([]);
  const [reload, setReload] = useState(0);
  const chosen = useRef(false); // a searched area beats a late location answer

  function locate() {
    chosen.current = false;
    setStatus("locating");
    setMessage("");
    const fail = (text) => { if (!chosen.current) { setStatus("manual"); setMessage(text); } };
    if (!navigator.geolocation) return fail("This browser cannot share location. Search for your area.");
    navigator.geolocation.getCurrentPosition(
      ({ coords }) => !chosen.current && setSpot({ lat: coords.latitude.toFixed(3), lon: coords.longitude.toFixed(3), mine: true }),
      (e) => fail(e.code === 1 ? "Location permission was denied. Search for your area instead." : "Your location could not be found. Search for your area, or try again."),
      { timeout: 15000, maximumAge: 300000 }
    );
  }
  useEffect(locate, []);

  useEffect(() => {
    if (!spot) return;
    const stop = new AbortController();
    setStatus("loading");
    setMessage("");
    setData(null);
    call({ lat: spot.lat, lon: spot.lon, radius }, stop.signal)
      .then((d) => {
        setData(d);
        setPicked(d.grounds.slice(0, 3).map((g) => g.ground));
        setStatus("done");
      })
      .catch((e) => { if (e.name !== "AbortError") { setStatus("error"); setMessage(e.message); } });
    return () => stop.abort();
  }, [spot, radius, reload]);

  async function search(event) {
    event.preventDefault();
    if (query.trim().length < 2) return;
    setMatches("loading");
    try { setMatches((await call({ q: query.trim() })).places); }
    catch (e) { setMatches(null); setMessage(e.message); }
  }

  function choose(p) {
    chosen.current = true;
    setMatches(null);
    setQuery("");
    setSpot({ lat: p.lat.toFixed(3), lon: p.lon.toFixed(3), name: p.name });
  }

  const wider = RADII.find((r) => r > radius);
  const best = data?.recommended && data.grounds[0];
  const compared = data?.grounds.filter((g) => picked.includes(g.ground)) || [];
  const toggle = (name) => setPicked((p) => (p.includes(name) ? p.filter((n) => n !== name) : [...p, name]));

  return (
    <main>
      <header>
        <h1>Clear Air Window</h1>
        <p>{spot ? (spot.mine ? "Near you: " : "Searching near ") + (data?.place || spot.name || `${spot.lat}, ${spot.lon}`) : "Where can we practise?"}</p>
        <form onSubmit={search}>
          <input value={query} onChange={(e) => setQuery(e.target.value)} placeholder="Change location: area or city" aria-label="Area or city" maxLength={100} />
          <button>Search</button>
          <button type="button" onClick={() => { setSpot(null); setData(null); locate(); }}>Use my location</button>
        </form>
        {matches === "loading" && <p>Searching…</p>}
        {Array.isArray(matches) && (
          <ul className="matches">
            {matches.length === 0 && <li>No place matched. Try adding the city name.</li>}
            {matches.map((p) => <li key={`${p.lat},${p.lon}`}><button onClick={() => choose(p)}>{p.name}</button></li>)}
          </ul>
        )}
        <label>Search radius{" "}
          <select value={radius} onChange={(e) => setRadius(Number(e.target.value))}>
            {RADII.map((r) => <option key={r} value={r}>{r} km</option>)}
          </select>
        </label>
      </header>

      <div aria-live="polite">
        {status === "locating" && <p>Waiting for your location. Allow access, or search above.</p>}
        {status === "loading" && <p className="loading">Finding grounds and reading nearby stations…</p>}
        {message && <p role="alert">{message}</p>}
        {status === "error" && <button onClick={() => setReload((n) => n + 1)}>Try again</button>}
      </div>

      {data && status === "done" && (
        <>
          <section className={`verdict ${best ? slug(best.category) : "none"}`}>
            <h2>{data.grounds.length ? data.summary : `No cricket or sports grounds are mapped within ${radius} km.`}</h2>
            {data.grounds.length > 0 && <p>{data.advice}</p>}
            {best && <p>{best.why} {best.confidenceReason}</p>}
            {data.warnings.map((w) => <p key={w} className="warn">{w}</p>)}
            {data.grounds.length < 3 && wider && <button onClick={() => setRadius(wider)}>Widen search to {wider} km</button>}
          </section>

          {compared.length > 1 && (
            <section>
              <h2>Side by side</h2>
              <div className="scroll">
                <table>
                  <thead><tr><th />{compared.map((g) => <th key={g.ground}>{g.ground}</th>)}</tr></thead>
                  <tbody>
                    {ROWS.map(([label, value]) => (
                      <tr key={label}><th>{label}</th>{compared.map((g) => <td key={g.ground}>{value(g)}</td>)}</tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </section>
          )}

          <ol className="grounds">
            {data.grounds.map((g) => (
              <li key={g.ground} className={slug(g.category)}>
                <h3>{g.rank}. {g.ground}</h3>
                <p><strong>{g.pm25 == null ? "Not enough data" : `${g.pm25} µg/m³`}</strong> {g.category}</p>
                {g.status === "ok" && (
                  <p>{source(g)}: {g.stationName}, {g.distanceKm} km from the ground. Reported {when(g)}.</p>
                )}
                <p><span className={`badge ${g.confidence}`}>Confidence: {g.confidence}</span> {g.confidenceReason}</p>
                <p>{g.why}</p>
                <p className="meta">
                  {g.fromYouKm} km from {spot.mine ? "you" : "the searched point"}. {g.cricket ? "Mapped for cricket." : "General sports ground, so check it suits cricket."}{g.private && " Private, so ask permission."}{" "}
                  <a href={`https://www.openstreetmap.org/?mlat=${g.lat}&mlon=${g.lon}#map=17/${g.lat}/${g.lon}`} target="_blank" rel="noreferrer">View map</a>
                </p>
                <label><input type="checkbox" checked={picked.includes(g.ground)} onChange={() => toggle(g.ground)} /> Compare</label>
              </li>
            ))}
          </ol>
          <footer>
            Checked at {new Date(data.generatedAt).toLocaleTimeString()}. <button onClick={() => setReload((n) => n + 1)}>Refresh</button>
            <p>A low reading at a station does not mean the air at a ground is safe. Grounds and places © OpenStreetMap contributors. Readings from OpenAQ.</p>
          </footer>
        </>
      )}
    </main>
  );
}

createRoot(document.getElementById("root")).render(<App />);
