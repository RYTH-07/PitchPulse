import { useMemo, useState } from "react";
import { MotionConfig } from "motion/react";
import { TriangleAlert } from "lucide-react";
import { BlurFade } from "@/components/magicui/blur-fade";
import { BottomBar } from "@/components/BottomBar";
import { Comparison } from "@/components/Comparison";
import { MapSection } from "@/components/MapSection";
import { GroundCard } from "@/components/GroundCard";
import { Navbar } from "@/components/Navbar";
import { RADII, SearchPanel } from "@/components/SearchPanel";
import { EmptyState, ErrorState, LoadingState, WaitingState } from "@/components/StateViews";
import { Verdict } from "@/components/Verdict";
import { Alert, AlertDescription } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { useGrounds } from "@/hooks/useGrounds";
import { useLightMotion } from "@/hooks/useLightMotion";
import { useNow } from "@/hooks/useNow";
import { usePlaceSearch } from "@/hooks/usePlaceSearch";
import { useSpot } from "@/hooks/useSpot";
import { annotate, formatTime } from "@/lib/air";
import { MAP_ENABLED } from "@/lib/mapFocus";

const FIRST_CARDS = 6;
const Plain = ({ children }) => children; // phones skip the blur-in animation

export default function App() {
  const { spot, locating, notice, askFirst, locate, choose } = useSpot();
  const light = useLightMotion();
  const Fade = light ? Plain : BlurFade;
  const [radius, setRadius] = useState(5);
  const [showAll, setShowAll] = useState(false);
  const search = usePlaceSearch();
  const { data, loading, error, fetchedAt, fromCache, reload } = useGrounds(spot, radius);
  const now = useNow();

  const grounds = useMemo(
    () => annotate(data?.grounds ?? [], Math.max(0, Math.floor((now - fetchedAt) / 60000))),
    [data, now, fetchedAt]
  );
  const best = data?.recommended ? grounds.find((g) => g.ground === data.recommended) : null;
  const cleaner = data?.cleanerButLessCertain ? grounds.find((g) => g.ground === data.cleanerButLessCertain) : null;
  const usableCount = grounds.filter((g) => g.usable).length;
  const staleCount = grounds.filter((g) => g.usable && g.isStale).length;
  const staleHours = Math.round((data?.staleAfterMin ?? 120) / 60);
  const sections = ["best", ...(usableCount >= 2 ? ["compare"] : []), "grounds", ...(MAP_ENABLED ? ["map"] : [])];
  const wider = RADII.find((km) => km > radius);
  const fromLabel = spot?.mine ? "From you" : "From search point";
  const shown = showAll ? grounds : grounds.slice(0, FIRST_CARDS);

  const placeLine = spot && `${spot.mine ? "Near you" : "Near"}: ${data?.place || spot.label || `${spot.lat}, ${spot.lon}`}`;
  const refresh = spot ? reload : locate;

  return (
    <MotionConfig reducedMotion="user">
      <div className="overflow-x-clip">
        <Navbar loading={loading || locating} onRefresh={refresh} />

        <main className="mx-auto max-w-5xl space-y-4 px-4 py-4 pb-28 sm:px-6 md:space-y-6 md:py-6">
          <Fade>
            <SearchPanel
              placeLine={placeLine}
              radius={radius}
              onRadius={setRadius}
              locating={locating}
              onLocate={locate}
              search={search}
              onChoose={choose}
            />
          </Fade>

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
                  <Verdict data={data} best={best} cleaner={cleaner} fromLabel={fromLabel} />
                </Fade>
              </section>

              <Comparison grounds={grounds} />

              <section id="grounds" className="scroll-mt-20 space-y-3">
                <h2 className="text-lg font-semibold">All grounds ({grounds.length})</h2>
                <div className="grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-3">
                  {shown.map((ground) => (
                    <GroundCard key={ground.ground} ground={ground} fromLabel={fromLabel} />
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
