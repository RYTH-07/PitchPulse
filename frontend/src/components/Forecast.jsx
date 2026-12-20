import { useEffect, useRef } from "react";
import { CalendarClock, ChevronDown, CloudRain, TriangleAlert } from "lucide-react";
import { Alert, AlertDescription } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { Card, CardDescription, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { formatHour, formatWindow, verdictOf, verdictStyle } from "@/lib/profiles";

const CHART_H = 96; // px
const RAIN_LIMIT = 60; // same as the backend

function Chart({ hours, limits, best }) {
  const top = Math.max(limits.avoidAbove * 1.3, ...hours.map((h) => h.pm25));
  const y = (value) => Math.min(CHART_H, Math.max(2, (value / top) * CHART_H));
  const inBest = (h) => best && h.t >= best.start && h.t < best.end;
  const box = useRef(null);

  // Bring the best window into view (the strip is wider than a phone screen)
  useEffect(() => {
    const first = box.current?.querySelector("[data-best]");
    if (box.current) box.current.scrollTo({ left: first ? Math.max(0, first.offsetLeft - 24) : 0 });
  }, [best?.start, hours[0]?.t]);

  return (
    <div ref={box} className="-mx-1 overflow-x-auto px-1 pb-2" tabIndex={0} aria-label="Hourly PM2.5 forecast, scrolls sideways">
      <div className="relative w-max">
        {/* limit lines */}
        {[limits.goMax, limits.avoidAbove].map((limit) => (
          <div key={limit} className="pointer-events-none absolute inset-x-0 border-t border-dashed border-white/20" style={{ bottom: 36 + y(limit) }} />
        ))}
        <ul className="flex items-end gap-1" style={{ paddingTop: 20 }}>
          {hours.map((h, i) => {
            const style = verdictStyle(verdictOf(h.pm25, limits));
            const newDay = i === 0 || h.date !== hours[i - 1].date;
            return (
              <li
                key={h.t}
                data-best={inBest(h) ? "" : undefined}
                className={`relative flex w-7 shrink-0 flex-col items-center justify-end rounded-md ${inBest(h) ? "bg-emerald-400/15 ring-1 ring-emerald-400/50" : ""} ${newDay && i > 0 ? "ml-2" : ""}`}
                aria-label={`${h.dayLabel} ${formatHour(h.hour)}: PM2.5 ${h.pm25}, ${h.category}${h.isDay ? "" : ", night"}${h.rain >= RAIN_LIMIT ? `, ${h.rain}% chance of rain` : ""}${inBest(h) ? ", best window" : ""}`}
              >
                {newDay && <span className="absolute -top-5 left-0 whitespace-nowrap text-[10px] font-medium text-muted-foreground">{h.dayLabel}</span>}
                <span className="mb-0.5 text-[10px] tabular-nums text-muted-foreground">{Math.round(h.pm25)}</span>
                <div className={`w-4 rounded-t ${style.bar} ${h.isDay ? "" : "opacity-35"}`} style={{ height: y(h.pm25) }} />
                <span className="mt-1 flex h-4 items-center text-[10px] tabular-nums text-muted-foreground">
                  {formatHour(h.hour).replace(" ", "").toLowerCase().replace("m", "")}
                </span>
                <span className="flex h-4 items-center">
                  {h.rain >= RAIN_LIMIT ? <CloudRain className="size-3 text-sky-300" aria-hidden /> : null}
                </span>
              </li>
            );
          })}
        </ul>
      </div>
    </div>
  );
}

export function Forecast({ forecast, loading, error, onRetry, profile, groundName, liveNow }) {
  const view = forecast?.profiles?.[profile.id];
  const hours = forecast?.hours ?? [];
  const best = view?.windows?.[0];
  const alternatives = view?.windows?.slice(1) ?? [];
  const tone = verdictStyle(best?.verdict);
  const modelNow = hours[0]?.pm25;

  return (
    <Card id="forecast" className="scroll-mt-20">
      <div className="space-y-1">
        <CardTitle className="flex items-center gap-2">
          <CalendarClock className="size-5 text-emerald-400" />
          Forecast &amp; best time
        </CardTitle>
        <CardDescription>
          Next 48 hours{groundName ? ` for ${groundName}` : ""}, for {profile.label.toLowerCase()}.
        </CardDescription>
      </div>

      {loading && !forecast && <Skeleton className="h-52" />}

      {error && !forecast && (
        <Alert variant="warning">
          <TriangleAlert />
          <div className="min-w-0 space-y-2">
            <AlertDescription>{error}</AlertDescription>
            <Button variant="outline" onClick={onRetry} className="h-11">Try again</Button>
          </div>
        </Alert>
      )}

      {forecast && view && (
        <>
          <div className={`rounded-xl border p-3 ${best ? tone.badge : "border-white/15 bg-white/5"}`}>
            {best && groundName && view.headline.startsWith("Best time") && (
              <p className="text-xs font-medium uppercase tracking-wide text-foreground/70">Your plan</p>
            )}
            <p className="text-pretty text-base font-semibold text-foreground">
              {best && groundName && view.headline.startsWith("Best time") ? `${groundName}, ${view.headline.replace("Best time: ", "").replace(/\.$/, "")}` : view.headline}
            </p>
            <p className="mt-0.5 text-pretty text-sm text-foreground/80">{view.detail}</p>
            {forecast.smog?.text && <p className="mt-2 text-sm text-foreground/90">{forecast.smog.text}</p>}
            {best && (
              <p className="mt-2 text-xs tabular-nums text-foreground/70">
                {formatWindow(best)} · {best.hours} h · average {best.avgPm25} µg/m³
                {Number.isFinite(best.tempC) && ` · about ${best.tempC}°C`}
                {Number.isFinite(best.rainChance) && best.rainChance > 0 && ` · ${best.rainChance}% rain chance`}
              </p>
            )}
          </div>

          {alternatives.length > 0 && (
            <div>
              <p className="mb-1.5 text-xs text-muted-foreground">Other slots, in order of cleanliness</p>
              <ul className="flex flex-wrap gap-2">
                {alternatives.map((w) => (
                  <li key={w.start} className={`rounded-lg border px-3 py-1.5 text-xs tabular-nums ${verdictStyle(w.verdict).badge}`}>
                    {formatWindow(w)} · {w.avgPm25}
                  </li>
                ))}
              </ul>
            </div>
          )}

          {hours.length > 0 && (
            <details className="group text-sm">
              <summary className="flex min-h-11 cursor-pointer list-none items-center justify-between text-muted-foreground [&::-webkit-details-marker]:hidden">
                Show hourly forecast (daylight)
                <ChevronDown className="size-4 transition-transform group-open:rotate-180" />
              </summary>
              <Chart hours={hours.filter((h) => h.isDay)} limits={profile.limits} best={best} />
              <div className="flex flex-wrap gap-x-4 gap-y-1 pt-2 text-xs text-muted-foreground">
                {["go", "caution", "avoid"].map((v) => (
                  <span key={v} className="flex items-center gap-1.5">
                    <span className={`size-2.5 rounded-sm ${verdictStyle(v).bar}`} />
                    {v === "go" ? `Up to ${profile.limits.goMax}` : v === "caution" ? `${profile.limits.goMax}–${profile.limits.avoidAbove}` : `Above ${profile.limits.avoidAbove}`}
                  </span>
                ))}
                <span className="flex items-center gap-1"><CloudRain className="size-3" /> rain likely</span>
              </div>
            </details>
          )}

          <p className="text-pretty text-xs text-muted-foreground">
            This is a regional computer forecast, not a sensor on the pitch, so use it to pick <em>when</em> the air should be cleaner.
            {forecast.adjustment
              ? ` It is scaled to the live station reading for this ground (${forecast.adjustment.stationNow} now, the model said ${forecast.adjustment.modelNow}), so the levels follow what the station sees.`
              : Number.isFinite(modelNow) && Number.isFinite(liveNow)
                ? ` Right now the model says ${modelNow} and the nearest station says ${liveNow} µg/m³; the forecast is not scaled because that reading is missing, doubtful or too small to scale.`
                : ""}{" "}
            Only dry daylight hours are suggested.
          </p>
        </>
      )}

      {error && forecast && <p role="status" className="text-xs text-amber-200">Could not refresh the forecast. Showing the last one.</p>}
    </Card>
  );
}
