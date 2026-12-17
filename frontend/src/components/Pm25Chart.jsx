import { motion } from "motion/react";
import { getPm25Status, hasReading } from "@/lib/airQuality";

export function Pm25Chart({ grounds }) {
  const rows = grounds.filter(hasReading);
  if (rows.length === 0) return null;
  const max = Math.max(60, ...rows.map((g) => g.reading.pm25));

  return (
    <section id="compare" className="glass scroll-mt-20 rounded-2xl p-5">
      <h2 className="text-lg font-semibold">PM2.5 comparison</h2>
      <p className="text-xs text-muted-foreground">µg/m³, lower is better</p>
      <ul className="mt-4 space-y-4">
        {rows.map((g) => (
          <li key={g.ground}>
            <div className="mb-1.5 flex justify-between gap-3 text-xs">
              <span>{g.ground}</span>
              <strong className="tabular-nums">{g.reading.pm25}</strong>
            </div>
            <div className="neu-inset h-3 overflow-hidden rounded-full">
              <motion.div
                initial={{ width: 0 }}
                animate={{ width: `${(g.reading.pm25 / max) * 100}%` }}
                transition={{ duration: 0.8, ease: "easeOut" }}
                className="h-full rounded-full"
                style={{ background: getPm25Status(g.reading.pm25).color }}
              />
            </div>
          </li>
        ))}
      </ul>
    </section>
  );
}
