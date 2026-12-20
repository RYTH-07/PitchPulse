import { CloudRain, Droplets, Thermometer, Wind } from "lucide-react";
import { Card, CardDescription, CardTitle } from "@/components/ui/card";

// Same colours the rest of the app uses for good / fair / poor / bad. Points and statuses come from the backend (scoring.py).
const STATUS = {
  good: { text: "text-emerald-300", bar: "#34d399" },
  fair: { text: "text-yellow-300", bar: "#facc15" },
  poor: { text: "text-orange-300", bar: "#fb923c" },
  bad: { text: "text-red-300", bar: "#f87171" },
};
const status = (key) => STATUS[key] ?? STATUS.fair;

const round = (value, digits = 0) => (Number.isFinite(value) ? Number(value.toFixed(digits)) : null);

// One small tile per measurement. A missing value shows a dash instead of a made-up number.
function Tile({ Icon, label, value, unit }) {
  return (
    <div className="rounded-xl border border-white/10 bg-white/[0.03] p-3">
      <p className="flex items-center gap-1.5 text-xs text-muted-foreground">
        {Icon && <Icon className="size-3.5" aria-hidden />}
        {label}
      </p>
      <p className="mt-1 text-lg font-semibold tabular-nums leading-none">
        {value ?? "–"}
        {value !== null && value !== undefined && <span className="ml-1 text-xs font-normal text-muted-foreground">{unit}</span>}
      </p>
    </div>
  );
}

// Weather, extra pollutants and the play score of the recommended ground. The score is extra information:
// the ranking and the verdict still come from PM2.5 alone.
export function Conditions({ conditions, ground }) {
  if (!conditions) return null;
  if (!conditions.available) {
    return (
      <p role="status" className="text-xs text-muted-foreground">
        Weather and extra pollutant data is not available right now, so only PM2.5 is shown.
      </p>
    );
  }
  const score = ground?.playScore ?? null;

  return (
    <section id="conditions" className="scroll-mt-20" aria-label="Weather and pollutants">
      <Card>
        <div className="space-y-1">
          <CardTitle>Weather &amp; air mix</CardTitle>
          <CardDescription>
            Heat, wind, rain and other pollutants around this area, combined into one play score for the top ground.
          </CardDescription>
        </div>

        {score && (
          <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:gap-6">
            <div className="shrink-0 text-center sm:text-left">
              <p className={`text-5xl font-bold tabular-nums leading-none ${status(score.value >= 75 ? "good" : score.value >= 50 ? "fair" : score.value >= 25 ? "poor" : "bad").text}`}>
                {score.value}
                <span className="text-lg font-medium text-muted-foreground">/100</span>
              </p>
              <p className="mt-1 text-sm font-medium">{score.label} conditions</p>
              {score.limitedBy && <p className="text-xs text-muted-foreground">Held back by {score.limitedBy}</p>}
            </div>

            <ul className="min-w-0 flex-1 space-y-2" aria-label="What makes up the score">
              {score.factors.map((f) => (
                <li key={f.key} className="grid grid-cols-[4.5rem_1fr_auto] items-center gap-x-3 text-xs">
                  <span className="text-muted-foreground">{f.label}</span>
                  <div
                    role="img"
                    aria-label={`${f.label} ${f.value} ${f.unit}: ${f.status}, ${f.points} out of 100`}
                    className="h-1.5 rounded-full bg-white/10"
                  >
                    <div className="h-full rounded-full" style={{ width: `${Math.max(f.points, 3)}%`, background: status(f.status).bar }} />
                  </div>
                  <span className={`min-w-[5.5rem] text-right tabular-nums ${status(f.status).text}`}>
                    {f.value} {f.unit}
                  </span>
                </li>
              ))}
            </ul>
          </div>
        )}

        <div className="grid grid-cols-2 gap-2 sm:grid-cols-4">
          <Tile Icon={Thermometer} label="Temperature" value={round(conditions.temperatureC)} unit="°C" />
          <Tile Icon={Thermometer} label="Heat index" value={round(conditions.heatIndexC)} unit="°C" />
          <Tile Icon={Droplets} label="Humidity" value={round(conditions.humidity)} unit="%" />
          <Tile Icon={Wind} label="Wind" value={round(conditions.windKmh)} unit="km/h" />
          <Tile Icon={CloudRain} label="Rain now" value={round(conditions.precipMm, 1)} unit="mm" />
          <Tile label="PM10" value={round(conditions.pm10)} unit="µg/m³" />
          <Tile label="Ozone (O₃)" value={round(conditions.ozone)} unit="µg/m³" />
          <Tile label="NO₂" value={round(conditions.no2)} unit="µg/m³" />
        </div>

        {score && score.missing.length > 0 && (
          <p className="text-xs text-muted-foreground">Not in the score (no data): {score.missing.join(", ")}.</p>
        )}
        <p className="text-pretty text-xs text-muted-foreground">
          Weather, PM10, ozone and NO₂ are model estimates for the area from Open-Meteo, not readings from the ground. The play score
          is a guide and does not change the ranking or the verdict.
        </p>
      </Card>
    </section>
  );
}
