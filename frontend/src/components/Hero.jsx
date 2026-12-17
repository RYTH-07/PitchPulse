import { motion } from "motion/react";
import { Trophy } from "lucide-react";
import { formatAge, getPm25Status, hasReading } from "@/lib/airQuality";

export function Hero({ ground }) {
  const found = hasReading(ground);
  const status = getPm25Status(ground?.reading?.pm25);

  return (
    <motion.section
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      className="relative overflow-hidden rounded-2xl border border-primary/30 bg-gradient-to-br from-primary/25 via-card to-card p-6 sm:p-8"
    >
      <p className="flex items-center gap-2 text-xs font-semibold uppercase tracking-widest text-emerald-300">
        <Trophy className="h-4 w-4" />
        {ground?.isStale ? "Lowest PM2.5 in last reading" : "Lowest PM2.5 right now"}
      </p>

      {found ? (
        <div className="mt-4 flex flex-col gap-6 sm:flex-row sm:items-end sm:justify-between">
          <div className="space-y-3">
            <h2 className="text-3xl font-bold tracking-tight sm:text-4xl">{ground.ground}</h2>
            <span className={`inline-block rounded-full border px-3 py-1 text-xs font-medium ${status.badgeClass}`}>
              {status.label}
            </span>
            <p className="max-w-md text-sm text-muted-foreground">
              {ground.isStale
                ? "This reading is old. Check for a newer one before planning practice."
                : status.advice}
            </p>
          </div>
          <div className="sm:text-right">
            <p className="text-6xl font-bold tracking-tighter tabular-nums" style={{ color: status.color }}>
              {ground.reading.pm25}
            </p>
            <p className="mt-1 text-sm text-muted-foreground">µg/m³ PM2.5 · {formatAge(ground.ageMinutes)}</p>
          </div>
        </div>
      ) : (
        <p className="mt-4 text-muted-foreground">No ground has a reading yet.</p>
      )}
    </motion.section>
  );
}
