import { Card, CardDescription, CardTitle } from "@/components/ui/card";
import { bandOf, CONFIDENCE, formatAge, formatKm } from "@/lib/air";

// Bars instead of a table, so it fits a 375px screen without sideways scrolling
export function Comparison({ grounds }) {
  const rows = grounds.filter((g) => g.usable);
  if (rows.length < 2) return null;
  const scale = Math.max(50, ...rows.map((g) => g.pm25));

  return (
    <Card id="compare" className="scroll-mt-20">
      <div className="space-y-1">
        <CardTitle>Compare PM2.5</CardTitle>
        <CardDescription>µg/m³, lower is better. Faded bars are low-confidence readings.</CardDescription>
      </div>
      <ul className="space-y-4">
        {rows.map((g) => (
          <li key={g.ground}>
            <div className="flex items-baseline justify-between gap-3 text-sm">
              <span className="min-w-0 truncate">{g.rank}. {g.ground}</span>
              <span className="font-semibold tabular-nums">{g.pm25}</span>
            </div>
            <div className="mt-1.5 h-2 overflow-hidden rounded-full bg-white/[0.08]">
              <div
                className={`h-full rounded-full transition-[width] duration-500 ${bandOf(g.category).bar} ${g.confidence === "low" ? "opacity-50" : ""}`}
                style={{ width: `${(g.pm25 / scale) * 100}%` }}
              />
            </div>
            <p className="mt-1 text-xs tabular-nums text-muted-foreground">
              {formatKm(g.distanceKm)} to station · {formatAge(g.age)} · {(CONFIDENCE[g.confidence] ?? CONFIDENCE.none).label}
            </p>
          </li>
        ))}
      </ul>
    </Card>
  );
}
