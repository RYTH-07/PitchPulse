import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { MotionConfig } from "motion/react";
import { TriangleAlert } from "lucide-react";
import { BlurFade } from "@/components/magicui/blur-fade";
import { BottomBar } from "@/components/BottomBar";
import { Comparison } from "@/components/Comparison";
import { Conditions } from "@/components/Conditions";
import { Explain } from "@/components/Explain";
import { Forecast } from "@/components/Forecast";
import { ProfilePicker } from "@/components/ProfilePicker";
import { MapSection } from "@/components/MapSection";
import { GroundCard } from "@/components/GroundCard";
import { Navbar } from "@/components/Navbar";
import { Landing } from "@/components/Landing";
import { RADII, SearchPanel } from "@/components/SearchPanel";
import { EmptyState, ErrorState, LoadingState, WaitingState } from "@/components/StateViews";
import { Verdict } from "@/components/Verdict";
import { Alert, AlertDescription } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { useForecast } from "@/hooks/useForecast";
import { useGrounds } from "@/hooks/useGrounds";
import { useLightMotion } from "@/hooks/useLightMotion";
import { useNow } from "@/hooks/useNow";
import { usePlaceSearch } from "@/hooks/usePlaceSearch";
import { useProfile } from "@/hooks/useProfile";
import { useSpot } from "@/hooks/useSpot";
import { annotate, bandColor, formatTime, splitName } from "@/lib/air";
import { MAP_ENABLED } from "@/lib/mapFocus";
import { PROFILES } from "@/lib/profiles";

const FIRST_CARDS = 6;
const Plain = ({ children }) => children; // phones skip the blur-in animation

// Smooth scroll, unless the person asked their device for less motion
const slideTo = (id) => {
  const el = document.getElementById(id);
  if (!el) return;
  const calm = window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
  el.scrollIntoView({ behavior: calm ? "auto" : "smooth", block: "start" });
};

export default function App() {
  const { spot, locating, notice, askFirst, locate, choose } = useSpot();
  const light = useLightMotion();
  const Fade = light ? Plain : BlurFade;
  const [radius, setRadius] = useState(5);
  const [showAll, setShowAll] = useState(false);
  const search = usePlaceSearch();
  const { data, loading, error, fetchedAt, fromCache, reload } = useGrounds(spot, radius);
  const now = useNow();
  const [profileId, setProfileId] = useProfile();

  // A new search should end on its results. Refresh and radius changes stay where they are.
  const slideNext = useRef(false);
  const pick = useCallback((place) => { slideNext.current = true; choose(place); }, [choose]);
  const locateAndSlide = useCallback(() => { slideNext.current = true; locate(); }, [locate]);
  useEffect(() => {
    if (!slideNext.current) return;
    if (error) slideNext.current = false;
    else if (data && !loading) {
      slideNext.current = false;
      requestAnimationFrame(() => slideTo(data.grounds?.length ? "best" : "search"));
    }
  }, [data, loading, error]);

  const grounds = useMemo(
    () => annotate(data?.grounds ?? [], Math.max(0, Math.floor((now - fetchedAt) / 60000))),
    [data, now, fetchedAt]
  );
  // Ranking is the same for every activity; only the verdict, summary and advice change with it.
  const view = useMemo(() => (data ? { ...data, ...(data.profiles?.[profileId] ?? {}) } : null), [data, profileId]);
  const profile = {
    id: profileId,
    label: PROFILES.find((p) => p.id === profileId)?.label ?? "",
    limits: data?.profiles?.[profileId] ?? { goMax: 35, avoidAbove: 55 },
  };
  const best = data?.recommended ? grounds.find((g) => g.ground === data.recommended) : null;
  const cleaner = data?.cleanerButLessCertain ? grounds.find((g) => g.ground === data.cleanerButLessCertain) : null;
  const usableCount = grounds.filter((g) => g.usable).length;
  const staleCount = grounds.filter((g) => g.usable && g.isStale).length;
  const staleHours = Math.round((data?.staleAfterMin ?? 120) / 60);
  const focus = best ?? grounds[0]; // the forecast is for the recommended ground, or the top-ranked one
  const forecast = useForecast(
    focus ? Number(focus.lat) : NaN,
    focus ? Number(focus.lon) : NaN,
    focus?.usable && focus.confidence !== "low" ? focus.pm25 : undefined // a doubtful reading must not scale the forecast
  );
  const focusTitle = focus ? splitName(focus) : null;
  const focusName = focusTitle && (/^cricket ground$/i.test(focusTitle.title) && focusTitle.locality ? focusTitle.locality : focusTitle.title);
  const hasConditions = Boolean(data?.conditions?.available);
  const sections = ["best", "forecast", ...(hasConditions ? ["conditions"] : []), ...(usableCount >= 2 ? ["compare"] : []), "grounds", ...(MAP_ENABLED ? ["map"] : [])];
  const links = data && grounds.length > 0
    ? [{ href: "#search", label: "Search" }, { href: "#best", label: "Best" }, { href: "#forecast", label: "Forecast" },
       ...(hasConditions ? [{ href: "#conditions", label: "Weather" }] : []),
       ...(usableCount >= 2 ? [{ href: "#compare", label: "Compare" }] : []), { href: "#grounds", label: "Grounds" }]
    : [{ href: "#search", label: "Search" }];
  const wider = RADII.find((km) => km > radius);
  const fromLabel = spot?.mine ? "From you" : "From search point";
  const shown = showAll ? grounds : grounds.slice(0, FIRST_CARDS);

  const minutesAgo = fetchedAt ? Math.max(0, Math.floor((now - fetchedAt) / 60000)) : null;
  const updated = data && minutesAgo !== null ? (minutesAgo < 1 ? "Updated just now" : `Updated ${minutesAgo} min ago`) : "";
  // A soft glow behind the page that follows the air band of the best ground
  const mood = best ? bandColor(best.category) : cleaner ? bandColor(cleaner.category) : "#34d399";

  const placeLine = spot && `${spot.mine ? "Near you" : "Near"}: ${data?.place || spot.label || `${spot.lat}, ${spot.lon}`}`;
  const refresh = spot ? reload : locate;

  return (
    <MotionConfig reducedMotion="user">
      <div className="relative overflow-x-clip">
        <div
          aria-hidden="true"
          className="pointer-events-none absolute inset-x-0 top-0 h-[480px] transition-[background] duration-1000 motion-reduce:transition-none"
          style={{ background: `radial-gradient(ellipse 70% 100% at 50% 0%, ${mood}2e, transparent 70%)` }}
        />
        <Navbar loading={loading || locating} onRefresh={refresh} updated={updated} links={links} />

        <Landing />

        <main className="relative mx-auto max-w-5xl space-y-4 px-4 py-4 pb-28 sm:px-6 md:space-y-6 md:py-6">
          <Fade>
            <SearchPanel
              placeLine={placeLine}
              radius={radius}
              onRadius={setRadius}
              locating={locating}
              onLocate={locateAndSlide}
              search={search}
              onChoose={pick}
            />
          </Fade>

          {spot && <Fade delay={0.02}><ProfilePicker profile={profileId} onChoose={setProfileId} limits={data ? profile.limits : null} outdated={Boolean(data) && !data.profiles} /></Fade>}

          {!spot && !locating && !notice && askFirst && (
            <WaitingState message="PitchPulse uses your location once to find cricket grounds near you, and does not store it. Tap “Use my location”, or search for an area above." />
          )}
          {!spot && locating && <WaitingState message="Waiting for your location. Allow access, or search for an area above." />}
          {!spot && !locating && notice && <WaitingState message={notice} />}

          {data && fromCache && (
            <p role="status" className="text-xs text-muted-foreground">
              Showing your last saved result from {formatTime(new Date(fetchedAt).toISOString())}
              {loading ? ". Updating…" : "."}
            </p>
          )}

          {error && <ErrorState message={error} hasData={Boolean(data)} loading={loading} onRetry={reload} />}
          {loading && !data && <LoadingState />}

          {data && grounds.length === 0 && <EmptyState radius={radius} wider={wider} onWiden={setRadius} />}

          {data && grounds.length > 0 && (
            <>
              {staleCount > 0 && best && (
                <Alert variant="warning">
                  <TriangleAlert />
                  <AlertDescription>
                    {staleCount} of {usableCount} readings are over {staleHours} hours old and shown as stale. Check each ground's age before you decide.
                  </AlertDescription>
                </Alert>
              )}

              <section id="best" className="scroll-mt-20">
                <Fade delay={0.05}>
                  <Verdict data={view} best={best} cleaner={cleaner} fromLabel={fromLabel} />
                </Fade>
                <div className="mt-3">
                  <Explain explain={data.explain} grounds={grounds} profile={profile} staleAfter={data.staleAfterMin} />
                </div>
              </section>

              <Forecast
                forecast={forecast.data}
                loading={forecast.loading}
                error={forecast.error}
                onRetry={forecast.retry}
                profile={profile}
                groundName={focusName}
                liveNow={focus?.usable ? focus.pm25 : undefined}
              />

              <Conditions conditions={data.conditions} ground={best ?? focus} />

              <Comparison grounds={grounds} />

              <section id="grounds" className="scroll-mt-20 space-y-3">
                <h2 className="text-lg font-semibold">All grounds ({grounds.length})</h2>
                <div className="grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-3">
                  {shown.map((ground) => (
                    <GroundCard key={ground.ground} ground={ground} fromLabel={fromLabel} profile={profile} best={best} staleAfter={data.staleAfterMin} />
                  ))}
                </div>
                {grounds.length > FIRST_CARDS && !showAll && (
                  <Button variant="outline" onClick={() => setShowAll(true)} className="h-11 w-full">
                    Show all {grounds.length} grounds
                  </Button>
                )}
              </section>

              {MAP_ENABLED && <MapSection grounds={grounds} />}

              <footer className="space-y-2 border-t border-white/10 pt-4 text-xs text-muted-foreground">
                <p className="text-pretty">
                  Checked at {formatTime(data.generatedAt)}. A low reading at a station does not mean the air at a ground is safe.
                </p>
                <p className="text-pretty">
                  {data.source === "openstreetmap" ? "Grounds and places © OpenStreetMap contributors." : "Grounds and map from Amazon Location Service."}{" "}
                  Readings from OpenAQ. Categories follow the US EPA PM2.5 scale.
                </p>
              </footer>
            </>
          )}
        </main>
        {data && grounds.length > 0 && <BottomBar ids={sections} />}
      </div>
    </MotionConfig>
  );
}
