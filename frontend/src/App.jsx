import { AlertCircle } from "lucide-react";
import { Navbar } from "@/components/Navbar";
import { OverviewCards } from "@/components/OverviewCards";
import { GroundCard } from "@/components/GroundCard";
import { useReadings } from "@/hooks/useReadings";

export default function App() {
  const { data, error, loading, refresh, isSample } = useReadings();
  const grounds = data?.grounds ?? [];

  return (
    <div className="min-h-screen bg-background text-foreground">
      <Navbar isSample={isSample} loading={loading} onRefresh={refresh} />

      <main className="mx-auto max-w-6xl space-y-8 px-4 py-8 sm:px-6">
        <section className="space-y-1">
          <h2 className="text-2xl font-bold tracking-tight sm:text-3xl">
            Where can we practise?
          </h2>
          <p className="text-sm text-muted-foreground">
            Compare nearby cricket grounds ranked by PM2.5. Lowest concentration comes first.
          </p>
        </section>

        {error && (
          <div
            role="alert"
            className="flex items-start gap-3 rounded-xl border border-rose-700/50 bg-rose-950/50 p-4 text-sm text-rose-200"
          >
            <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
            <p>{error}</p>
          </div>
        )}

        {loading && !data && (
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {[1, 2, 3, 4].map((n) => (
              <div
                key={n}
                className="h-28 animate-pulse rounded-xl border border-border bg-card"
              />
            ))}
          </div>
        )}

        {data && (
          <>
            <OverviewCards data={data} />

            <section className="space-y-4">
              <div className="flex items-center justify-between">
                <h3 className="text-lg font-semibold tracking-tight">
                  Ground Comparison
                </h3>
                <span className="text-xs text-muted-foreground">
                  {grounds.length} {grounds.length === 1 ? "ground" : "grounds"}
                </span>
              </div>

              {grounds.length === 0 ? (
                <div className="rounded-xl border border-border bg-card p-8 text-center text-sm text-muted-foreground">
                  No ground readings were returned. Check the data source and refresh.
                </div>
              ) : (
                <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
                  {grounds.map((g, index) => (
                    <GroundCard key={g.ground} ground={g} rank={index + 1} />
                  ))}
                </div>
              )}
            </section>
          </>
        )}
      </main>
    </div>
  );
}
