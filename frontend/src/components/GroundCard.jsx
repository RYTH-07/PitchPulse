import { motion } from "motion/react";
import { Clock, MapPin, Radio } from "lucide-react";
import { formatAge, formatDateTime, getPm25Status, hasReading } from "@/lib/airQuality";

export function GroundCard({ ground, rank }) {
  const found = hasReading(ground);
  const status = getPm25Status(ground.reading?.pm25);

  return (
    <motion.article
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay: rank * 0.06 }}
      className="flex flex-col rounded-xl border border-border bg-card p-5 transition-colors hover:border-primary/50"
    >
      <div className="flex items-start justify-between gap-3">
        <div>
          <span className="text-xs text-muted-foreground">#{rank}</span>
          <h3 className="text-lg font-semibold">{ground.ground}</h3>
        </div>
        <span className={`shrink-0 rounded-full border px-2.5 py-1 text-xs font-medium ${status.badgeClass}`}>
          {status.label}
        </span>
      </div>

      <p className="mt-4 text-3xl font-bold tabular-nums">
        {found ? ground.reading.pm25 : "—"}
        {found && <span className="ml-1.5 text-sm font-normal text-muted-foreground">µg/m³ PM2.5</span>}
      </p>
      <p className="mt-2 text-xs text-muted-foreground">{status.advice}</p>

      <div className="mt-auto pt-4">
        <div className="space-y-2 border-t border-border pt-4 text-xs text-muted-foreground">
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
          {!found && ground.reason && <p>{ground.reason}</p>}
        </div>
      </div>
    </motion.article>
  );
}
