import { Activity, Clock, MapPin, TrendingUp } from "lucide-react";
import { Reading } from "@/components/Reading";
import { formatDateTime, hasReading } from "@/lib/airQuality";

export function OverviewCards({ grounds, generatedAt }) {
  const readings = grounds.filter(hasReading);
  const average = readings.length
    ? Number((readings.reduce((sum, g) => sum + g.reading.pm25, 0) / readings.length).toFixed(1))
    : null;
  const highest = readings.at(-1);

  const stats = [
    { label: "Average", value: average === null ? "—" : <Reading value={average} />, sub: "µg/m³ PM2.5", icon: Activity },
    {
      label: "Highest",
      value: highest ? <Reading value={highest.reading.pm25} /> : "—",
      sub: highest ? highest.ground : "No readings",
      icon: TrendingUp,
    },
    { label: "Grounds", value: grounds.length, sub: `${readings.length} with readings`, icon: MapPin },
    { label: "Updated", value: formatDateTime(generatedAt), sub: "Your local time", icon: Clock, small: true },
  ];

  return (
    <section className="grid grid-cols-2 gap-4 lg:grid-cols-4">
      {stats.map(({ label, value, sub, icon: Icon, small }) => (
        <div key={label} className="neu rounded-2xl p-4">
          <div className="flex items-center justify-between gap-2 text-muted-foreground">
            <span className="text-[11px] font-medium uppercase tracking-wider">{label}</span>
            <Icon className="h-4 w-4 shrink-0 text-emerald-400" />
          </div>
          <p className={`mt-2 font-semibold tabular-nums ${small ? "text-base sm:text-xl" : "text-2xl"}`}>{value}</p>
          <p className="mt-1 line-clamp-2 text-xs text-muted-foreground">{sub}</p>
        </div>
      ))}
    </section>
  );
}
