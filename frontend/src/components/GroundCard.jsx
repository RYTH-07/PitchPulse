import { Clock, MapPin, Radio } from "lucide-react";
import { MagicCard } from "@/components/magicui/magic-card";
import { ShineBorder } from "@/components/magicui/shine-border";
import { Reading } from "@/components/Reading";
import { formatAge, formatDateTime, getPm25Status, hasReading } from "@/lib/airQuality";

export function GroundCard({ ground, rank, sharedWith }) {
  const found = hasReading(ground);
  const status = getPm25Status(ground.reading?.pm25);

  return (
    <MagicCard className="glass h-full rounded-2xl" gradientColor="#2ea86b" gradientOpacity={0.16}>
      {rank === 1 && found && <ShineBorder shineColor={["#34d399", "#38bdf8"]} />}
      <article className="p-5">
        <span className="text-xs text-muted-foreground">#{rank}</span>
        <h3 className="text-balance text-lg font-semibold leading-snug">{ground.ground}</h3>

        <div className="mt-4 flex items-center justify-between gap-3">
          <p className="text-3xl font-bold">
            {found ? <Reading value={ground.reading.pm25} /> : "—"}
            {found && <span className="ml-1.5 text-xs font-normal text-muted-foreground">µg/m³</span>}
          </p>
          <span className={`shrink-0 rounded-full border px-2.5 py-1 text-xs font-medium ${status.badgeClass}`}>
            {status.label}
          </span>
        </div>
        <p className="mt-2 text-xs text-muted-foreground">{status.advice}</p>

        <div className="neu-inset mt-4 space-y-2 rounded-xl p-3 text-xs text-muted-foreground">
          {ground.reading?.stationName && (
            <p className="flex items-start gap-2">
              <Radio className="h-3.5 w-3.5 shrink-0 text-emerald-400" />
              {ground.reading.stationName}
            </p>
          )}
          {Number.isFinite(ground.distanceKm) && (
            <p className="flex items-center gap-2">
              <MapPin className="h-3.5 w-3.5 shrink-0" />
              Station is {ground.distanceKm} km away
            </p>
          )}
          <p className={`flex items-center gap-2 ${ground.isStale ? "text-amber-300" : ""}`}>
            <Clock className="h-3.5 w-3.5 shrink-0" />
            {formatAge(ground.ageMinutes)} · {formatDateTime(ground.reading?.measuredAt)}
          </p>
          {sharedWith.length > 0 && <p>Same station as {sharedWith.join(", ")}.</p>}
          {!found && ground.reason && <p>{ground.reason}</p>}
        </div>
      </article>
    </MagicCard>
  );
}
