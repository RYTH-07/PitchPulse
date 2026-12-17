import { MotionConfig } from "motion/react";
import { BlurFade } from "@/components/magicui/blur-fade";
import { GroundCard } from "@/components/GroundCard";
import { Hero } from "@/components/Hero";
import { Navbar } from "@/components/Navbar";
import { OverviewCards } from "@/components/OverviewCards";
import { Pm25Chart } from "@/components/Pm25Chart";
import { EmptyState, ErrorState, LoadingState } from "@/components/StateViews";
import { StationMap } from "@/components/StationMap";
import { Ticker } from "@/components/Ticker";
import { useReadings } from "@/hooks/useReadings";
import { hasReading, prepareGrounds, STALE_AFTER_MINUTES } from "@/lib/airQuality";

export default function App() {
  const { data, error, loading, refresh, isSample } = useReadings();
  const grounds = prepareGrounds(data?.grounds);
  const hasStale = grounds.some((g) => g.isStale);
  const best = grounds[0];

  const tiedWith = hasReading(best)
    ? grounds.slice(1).filter((g) => g.reading?.pm25 === best.reading.pm25).map((g) => g.ground)
    : [];

  const sharingStation = (ground) =>
    grounds
      .filter((g) => g !== ground && g.reading?.stationId && g.reading.stationId === ground.reading?.stationId)
      .map((g) => g.ground);

  return (
    <MotionConfig reducedMotion="user">
      <Navbar isSample={isSample} loading={loading} onRefresh={refresh} />

      <main id="overview" className="mx-auto max-w-6xl scroll-mt-20 space-y-6 px-4 pt-5 pb-28 sm:px-6 md:pb-10">
        <h1 className="sr-only">Pitch Pulse: cricket ground air quality</h1>

        {error && <ErrorState message={error} />}
        {loading && !data && <LoadingState />}
        {data && grounds.length === 0 && <EmptyState />}

        {grounds.length > 0 && (
          <>
            {hasStale && (
              <p className="rounded-xl border border-amber-700/50 bg-amber-950/50 p-4 text-sm text-amber-200">
                Some readings are over {STALE_AFTER_MINUTES / 60} hours old. Don't rely on them for current conditions.
              </p>
            )}

            <BlurFade>
              <Hero ground={best} tiedWith={tiedWith} />
            </BlurFade>
            <Ticker grounds={grounds} />
            <BlurFade delay={0.1}>
              <OverviewCards grounds={grounds} generatedAt={data.generatedAt} />
            </BlurFade>

            <section id="grounds" className="scroll-mt-20 space-y-4">
              <h2 className="text-lg font-semibold">Ground comparison</h2>
              <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
                {grounds.map((g, index) => (
                  <BlurFade key={g.ground} inView delay={index * 0.08} className="h-full">
                    <GroundCard ground={g} rank={index + 1} sharedWith={sharingStation(g)} />
                  </BlurFade>
                ))}
              </div>
            </section>

            <Pm25Chart grounds={grounds} />
            <StationMap grounds={grounds} />
          </>
        )}
      </main>
    </MotionConfig>
  );
}
