import { useCallback, useRef, useState } from "react";

// Where the search is centred: the person's location or a place they searched for.
// Nothing is looked up on page load: the person taps "Use my location" or searches.
export function useSpot() {
  const [spot, setSpot] = useState(null); // { lat, lon, label?, mine }
  const [locating, setLocating] = useState(false);
  const [notice, setNotice] = useState("");
  const [askFirst, setAskFirst] = useState(true); // explain first; location is only requested when the person taps the button
  const chosen = useRef(false); // a searched place beats a late location answer

  const locate = useCallback(() => {
    chosen.current = false;
    setAskFirst(false);
    setNotice("");
    if (!("geolocation" in navigator)) {
      setNotice("This browser cannot share location. Search for your area instead.");
      return;
    }
    setLocating(true);
    navigator.geolocation.getCurrentPosition(
      ({ coords }) => {
        if (chosen.current) return;
        setLocating(false);
        setSpot({ lat: coords.latitude.toFixed(3), lon: coords.longitude.toFixed(3), mine: true });
      },
      (error) => {
        if (chosen.current) return;
        setLocating(false);
        setNotice(
          error.code === 1
            ? "Location permission was denied. Search for your area instead."
            : "Your location could not be found. Search for your area, or try again."
        );
      },
      { timeout: 15000, maximumAge: 300000 }
    );
  }, []);

  const choose = useCallback((place) => {
    chosen.current = true;
    setAskFirst(false);
    setLocating(false);
    setNotice("");
    setSpot({ lat: place.lat.toFixed(3), lon: place.lon.toFixed(3), label: place.name, mine: false });
  }, []);

  return { spot, locating, notice, askFirst, locate, choose };
}
