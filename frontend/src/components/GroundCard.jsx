import { Clock, MapPin, Radio } from "lucide-react";
import { getPm25Status } from "@/lib/airQuality";

export function GroundCard({ ground, rank }) {
  const pm25 = ground.reading?.pm25;
  const status = getPm25Status(pm25);
  const isTopPick = rank === 1 && pm25 !== undefined && pm25 !== null;

  return (
    <article
      className={`flex flex-col justify-between rounded-xl border bg-card p-5 transition-all hover:border-primary/50 ${
        isTopPick ? "border-primary/60 ring-1 ring-primary/30" : "border-border"
      }`}
    >
      <div>
        <div className="flex items-start justify-between gap-3">
          <div>
            <div className="flex items-center gap-2">
              <span className="text-xs font-medium text-muted-foreground">
                #{rank}
              </span>
              {isTopPick && (
                <span className="rounded-full bg-primary/25 px-2 py-0.5 text-[10px] font-semibold uppercase tracking-wide text-emerald-300">
                  Top Pick
                </span>
              )}
            </div>
            <h3 className="mt-1 text-lg font-semibold text-foreground">
              {ground.ground}
            </h3>
          </div>

          <span
            className={`shrink-0 rounded-full border px-2.5 py-1 text-xs font-medium ${status.badgeClass}`}
          >
            {status.label}
          </span>
        </div>

        <div className="mt-5 flex items-baseline gap-1.5">
          <span className="text-3xl font-bold tracking-tight text-foreground">
            {pm25 !== undefined && pm25 !== null ? pm25 : "—"}
          </span>
          {pm25 !== undefined && pm25 !== null && (
            <span className="text-sm text-muted-foreground">µg/m³ PM2.5</span>
          )}
        </div>

        <div className="mt-3 h-2 w-full overflow-hidden rounded-full bg-secondary">
          <div
            className={`h-full rounded-full transition-all duration-500 ${status.barClass}`}
            style={{ width: `${status.percent}%` }}
          />
        </div>

        <p className="mt-3 text-xs leading-relaxed text-muted-foreground">
          {status.advice}
        </p>
      </div>

      <div className="mt-5 space-y-2 border-t border-border pt-4 text-xs text-muted-foreground">
        {ground.reading?.stationName && (
          <div className="flex items-center gap-2">
            <Radio className="h-3.5 w-3.5 shrink-0 text-emerald-400" />
            <span className="truncate">{ground.reading.stationName}</span>
          </div>
        )}
        <div className="flex flex-wrap items-center gap-x-4 gap-y-1">
          {ground.distanceKm !== undefined && (
            <span className="inline-flex items-center gap-1.5">
              <MapPin className="h-3.5 w-3.5" />
              {ground.distanceKm} km away
            </span>
          )}
          {ground.ageMinutes !== undefined && (
            <span className="inline-flex items-center gap-1.5">
              <Clock className="h-3.5 w-3.5" />
              {ground.ageMinutes} min old
            </span>
          )}
        </div>
        {ground.reason && (
          <p className="text-[11px] text-muted-foreground/80">{ground.reason}</p>
        )}
      </div>
    </article>
  );
}
