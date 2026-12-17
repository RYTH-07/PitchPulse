import { Trophy } from "lucide-react";
import { AnimatedShinyText } from "@/components/magicui/animated-shiny-text";
import { BorderBeam } from "@/components/magicui/border-beam";
import { DotPattern } from "@/components/magicui/dot-pattern";
import { Reading } from "@/components/Reading";
import { formatAge, getPm25Status, hasReading } from "@/lib/airQuality";

export function Hero({ ground, tiedWith }) {
  const found = hasReading(ground);
  const status = getPm25Status(ground?.reading?.pm25);

  return (
    <section className="glass relative overflow-hidden rounded-3xl p-5 sm:p-8">
      <DotPattern className="text-emerald-400/20 [mask-image:radial-gradient(420px_circle_at_top_right,white,transparent)]" />
      <BorderBeam size={120} duration={9} colorFrom="#34d399" colorTo="#38bdf8" />

      <div className="relative">
        <p className="flex items-center gap-2 text-[11px] font-semibold uppercase tracking-widest text-emerald-300 sm:text-xs">
          <Trophy className="h-4 w-4 shrink-0" />
          <AnimatedShinyText className="mx-0 text-emerald-300 dark:text-emerald-300">
            {ground?.isStale ? "Lowest PM2.5 in last reading" : "Lowest PM2.5 right now"}
          </AnimatedShinyText>
        </p>

        {found ? (
          <div className="mt-4 flex flex-col gap-5 sm:flex-row sm:items-end sm:justify-between">
            <div className="space-y-3">
              <h2 className="text-balance text-2xl font-bold tracking-tight sm:text-4xl">{ground.ground}</h2>
              <span className={`inline-block rounded-full border px-3 py-1 text-xs font-medium ${status.badgeClass}`}>
                {status.label}
              </span>
              <p className="max-w-md text-sm text-muted-foreground">
                {ground.isStale ? "This reading is old. Check for a newer one before planning practice." : status.advice}
              </p>
              {tiedWith.length > 0 && (
                <p className="text-xs text-muted-foreground">Tied with {tiedWith.join(", ")}.</p>
              )}
            </div>
            <div className="neu-inset shrink-0 rounded-2xl px-6 py-4 text-center">
              <p className="text-5xl font-bold sm:text-6xl" style={{ color: status.color }}>
                <Reading value={ground.reading.pm25} />
              </p>
              <p className="mt-1 text-xs text-muted-foreground">µg/m³ PM2.5</p>
              <p className="text-xs text-muted-foreground">{formatAge(ground.ageMinutes)}</p>
            </div>
          </div>
        ) : (
          <p className="mt-4 text-muted-foreground">No ground has a reading yet.</p>
        )}
      </div>
    </section>
  );
}
