import { useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import "./style.css";

const API = import.meta.env.VITE_API_URL || "/results.json";

function App() {
  const [data, setData] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    fetch(API)
      .then((res) => (res.ok ? res.json() : Promise.reject()))
      .then(setData)
      .catch(() => setError("Could not load readings. Check the API or run run_local.py."));
  }, []);

  return (
    <main>
      <h1>Where can we practise?</h1>
      {error && <p role="alert">{error}</p>}
      {!data && !error && <p>Loading readings…</p>}
      {data && <p>Checked at {new Date(data.generatedAt).toLocaleTimeString()}. Lowest PM2.5 comes first.</p>}
      <ul>
        {data?.grounds.map((g) => (
          <li key={g.ground} className={g.status}>
            <h2>{g.ground}</h2>
            <strong>{g.reading ? `${g.reading.pm25} µg/m³` : "Not enough data"}</strong>
            <p>{g.reason}</p>
          </li>
        ))}
      </ul>
    </main>
  );
}

createRoot(document.getElementById("root")).render(<App />);
