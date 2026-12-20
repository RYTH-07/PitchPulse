import { useState } from "react";
import { LocateFixed, MapPin, Search } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card, CardDescription } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { ToggleGroup, ToggleGroupItem } from "@/components/ui/toggle-group";

export const RADII = [5, 10, 15]; // km; the API accepts 1 to 15

// One tap to see real results without typing
const QUICK_PLACES = [
  { name: "Velachery, Chennai", label: "Velachery", lat: 12.9791, lon: 80.2209 },
  { name: "T. Nagar, Chennai", label: "T. Nagar", lat: 13.0418, lon: 80.2341 },
  { name: "Anna Nagar, Chennai", label: "Anna Nagar", lat: 13.085, lon: 80.2101 },
  { name: "Connaught Place, Delhi", label: "Delhi (smog)", lat: 28.6315, lon: 77.2167 },
];

export function SearchPanel({ placeLine, radius, onRadius, locating, onLocate, search, onChoose }) {
  const [query, setQuery] = useState("");
  const [open, setOpen] = useState(false); // full search form, instead of the one-line summary

  const radiusToggle = (
      <ToggleGroup aria-label="Search radius" value={[String(radius)]} onValueChange={(value) => value[0] && onRadius(Number(value[0]))}>
        {RADII.map((km) => (
          <ToggleGroupItem key={km} value={String(km)} aria-label={`${km} kilometres`}>
            {km} km
          </ToggleGroupItem>
        ))}
      </ToggleGroup>
  );
  const compact = Boolean(placeLine) && !open && !Array.isArray(search.matches);

  if (compact) {
    return (
      <Card id="search" className="scroll-mt-20 gap-3 p-3 sm:p-4">
        <h1 className="sr-only">Where can we practise?</h1>
        <div className="flex items-start justify-between gap-3">
          <p className="flex min-w-0 items-center gap-1.5 self-center text-sm text-muted-foreground">
            <MapPin className="size-4 shrink-0 text-emerald-400" />
            <span className="min-w-0 text-pretty">{placeLine}</span>
          </p>
          <Button variant="outline" onClick={() => setOpen(true)} className="h-11 shrink-0 px-3">
            Change
          </Button>
        </div>
        <div className="flex">{radiusToggle}</div>
      </Card>
    );
  }

  return (
    <Card id="search" className="scroll-mt-20">
      <div className="space-y-1">
        <h1 className="text-balance text-2xl font-bold leading-tight tracking-tight">Where can we practise?</h1>
        <CardDescription>Compare nearby cricket grounds by PM2.5 from the closest air-quality stations.</CardDescription>
      </div>

      <form
        onSubmit={(event) => {
          event.preventDefault();
          search.run(query);
        }}
        className="flex gap-2"
      >
        <div className="relative min-w-0 flex-1">
          <Search className="pointer-events-none absolute left-3 top-1/2 size-4 -translate-y-1/2 text-muted-foreground" />
          <Input
            value={query}
            onValueChange={setQuery}
            placeholder="Area or city"
            aria-label="Area or city"
            maxLength={100}
            enterKeyHint="search"
            autoComplete="off"
            className="pl-9"
          />
        </div>
        <Button type="submit" disabled={search.searching} className="h-11 px-4">
          {search.searching ? "Searching…" : "Search"}
        </Button>
      </form>

      {search.error && <p role="alert" className="text-sm text-red-300">{search.error}</p>}
      {Array.isArray(search.matches) && (
        <ul className="divide-y divide-white/10 rounded-lg border border-white/10 text-sm">
          {search.matches.length === 0 && <li className="p-3 text-muted-foreground">No place matched. Try adding the city name.</li>}
          {search.matches.map((place) => (
            <li key={`${place.lat},${place.lon}`}>
              <button
                type="button"
                onClick={() => {
                  setQuery("");
                  search.clear();
                  setOpen(false);
                  onChoose(place);
                }}
                className="min-h-11 w-full px-3 py-2 text-left text-pretty hover:bg-white/[0.06] focus-visible:bg-white/[0.06] focus-visible:outline-none"
              >
                {place.name}
              </button>
            </li>
          ))}
        </ul>
      )}

      <div className="flex flex-wrap items-center gap-2" aria-label="Quick places">
        <span className="text-sm text-muted-foreground">Try:</span>
        {QUICK_PLACES.map((place) => (
          <Button
            key={place.label}
            variant="outline"
            onClick={() => { setQuery(""); search.clear(); setOpen(false); onChoose(place); }}
            className="h-11 rounded-full px-4"
          >
            {place.label}
          </Button>
        ))}
      </div>

      <div className="flex flex-wrap items-center gap-2">
        <Button variant="outline" onClick={() => { setOpen(false); onLocate(); }} disabled={locating} className="h-11 gap-2 px-3">
          <LocateFixed className={locating ? "animate-pulse" : ""} />
          {locating ? "Locating…" : "Use my location"}
        </Button>
        {radiusToggle}
      </div>

      {placeLine && (
        <p className="flex items-start gap-1.5 text-sm text-muted-foreground">
          <MapPin className="mt-0.5 size-4 shrink-0 text-emerald-400" />
          <span className="min-w-0 text-pretty">{placeLine}</span>
        </p>
      )}
    </Card>
  );
}
