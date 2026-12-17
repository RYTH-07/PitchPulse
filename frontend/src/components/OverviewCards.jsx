import { Activity, Clock, MapPin, TrendingUp } from "lucide-react";
import { formatDateTime, hasReading } from "@/lib/airQuality";

export function OverviewCards({ grounds, generatedAt }) {
  const readings = grounds.filter(hasReading);
  const average = readings.length
    ? (readings.reduce((sum, g) => sum + g.reading.pm25, 0) / readings.length).toFixed(1)
    : "—";
  const highest = readings.at(-1);

  const stats = [
    { label: "Average PM2.5", value: average, sub: "µg/m³", icon: Activity },
    {
      label: "Highest PM2.5",
      value: highest ? highest.reading.pm25 : "—",
      sub: highest ? highest.ground : "No readings",
      icon: TrendingUp,
    },
    { label: "Grounds", value: grounds.length, sub: `${readings.length} with readings`, icon: MapPin },
    { label: "Data generated", value: formatDateTime(generatedAt), sub: "Your local time", icon: Clock },
  ];

  return (
    <section className="grid grid-cols-2 gap-3 lg:grid-cols-4">
      {stats.map(({ label, value, sub, icon: Icon }) => (
        <div key={label} className="rounded-xl border border-border bg-card p-4">
          <div className="flex items-center justify-between gap-2 text-muted-foreground">
            <span className="text-xs font-medium uppercase tracking-wider">{label}</span>
            <Icon className="h-4 w-4 shrink-0 text-emerald-400" />
          </div>
          <p className="mt-3 text-xl font-semibold tabular-nums sm:text-2xl">{value}</p>
          <p className="mt-1 text-xs text-muted-foreground">{sub}</p>
        </div>
      ))}
    </section>
  );
}
