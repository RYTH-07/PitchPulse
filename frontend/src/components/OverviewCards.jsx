import { Activity, Clock, MapPin, Trophy } from "lucide-react";
import { formatTime } from "@/lib/airQuality";

export function OverviewCards({ data }) {
  const grounds = data?.grounds ?? [];
  const withReadings = grounds.filter(
    (g) => g.reading?.pm25 !== undefined && g.reading?.pm25 !== null
  );

  const bestGround = withReadings.length > 0 ? withReadings[0] : null;
  const avgPm25 =
    withReadings.length > 0
      ? (
          withReadings.reduce((sum, g) => sum + g.reading.pm25, 0) /
          withReadings.length
        ).toFixed(1)
      : "—";

  const stats = [
    {
      label: "Best Ground Now",
      value: bestGround ? bestGround.ground : "—",
      sub: bestGround
        ? `${bestGround.reading.pm25} µg/m³ PM2.5`
        : "No readings available",
      icon: Trophy,
      accent: "text-emerald-400",
    },
    {
      label: "Average PM2.5",
      value: avgPm25 === "—" ? "—" : `${avgPm25} µg/m³`,
      sub: `Across ${withReadings.length} reporting ground${
        withReadings.length === 1 ? "" : "s"
      }`,
      icon: Activity,
      accent: "text-sky-400",
    },
    {
      label: "Grounds Tracked",
      value: `${grounds.length}`,
      sub: "Sorted lowest PM2.5 first",
      icon: MapPin,
      accent: "text-amber-400",
    },
    {
      label: "Last Checked",
      value: formatTime(data?.generatedAt),
      sub: "Local browser time",
      icon: Clock,
      accent: "text-muted-foreground",
    },
  ];

  return (
    <section className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
      {stats.map((stat) => {
        const Icon = stat.icon;
        return (
          <div
            key={stat.label}
            className="rounded-xl border border-border bg-card p-5 transition-colors hover:border-primary/40"
          >
            <div className="flex items-center justify-between">
              <span className="text-xs font-medium uppercase tracking-wider text-muted-foreground">
                {stat.label}
              </span>
              <Icon className={`h-4 w-4 ${stat.accent}`} />
            </div>
            <p className="mt-3 truncate text-2xl font-semibold tracking-tight text-foreground">
              {stat.value}
            </p>
            <p className="mt-1 text-xs text-muted-foreground">{stat.sub}</p>
          </div>
        );
      })}
    </section>
  );
}
