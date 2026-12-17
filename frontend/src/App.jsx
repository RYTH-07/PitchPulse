import { MotionConfig } from "motion/react";
import { GroundCard } from "@/components/GroundCard";
import { Hero } from "@/components/Hero";
import { Navbar } from "@/components/Navbar";
import { OverviewCards } from "@/components/OverviewCards";
import { Pm25Chart } from "@/components/Pm25Chart";
import { EmptyState, ErrorState, LoadingState } from "@/components/StateViews";
import { StationMap } from "@/components/StationMap";
import { useReadings } from "@/hooks/useReadings";
import { prepareGrounds, STALE_AFTER_MINUTES } from "@/lib/airQuality";

export default function App() {
  const { data, error, loading, refresh, isSample } = useReadings();
  const grounds = prepareGrounds(data?.grounds);
  const hasStale = grounds.some((g) => g.isStale);

  return (
    <MotionConfig reducedMotion="user">
      <Navbar isSample={isSample} loading={loading} onRefresh={refresh} />

      <main id="overview" className="mx-auto max-w-6xl scroll-mt-20 space-y-6 px-4 py-6 sm:px-6">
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

            <Hero ground={grounds[0]} />
            <OverviewCards grounds={grounds} generatedAt={data.generatedAt} />

            <section id="grounds" className="scroll-mt-20 space-y-4">
              <h2 className="text-lg font-semibold">Ground comparison</h2>
              <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
                {grounds.map((g, index) => (
                  <GroundCard key={g.ground} ground={g} rank={index + 1} />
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
