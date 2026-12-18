import { Clock, MapPin, Radio } from "lucide-react";
import { formatAge, formatKm, formatTime } from "@/lib/air";

// Station, both distances and reading age. Used on the best-ground card and on every ground card.
export function Facts({ ground, fromLabel }) {
  const reported = formatTime(ground.lastReported);

  return (
    <div className="space-y-2 text-sm">
      {ground.stationName && (
        <p className="flex items-start gap-2 text-pretty">
          <Radio className="mt-0.5 size-4 shrink-0 text-emerald-400" />
          <span>{ground.sharesStation ? `Same sensor station: ${ground.stationName}` : ground.stationName}</span>
        </p>
      )}
      <dl className="space-y-1.5 tabular-nums">
        {ground.usable && (
          <div className="flex justify-between gap-4">
            <dt className="text-muted-foreground">Station to ground</dt>
            <dd>{formatKm(ground.distanceKm)}</dd>
          </div>
        )}
        <div className="flex justify-between gap-4">
          <dt className="text-muted-foreground">{fromLabel}</dt>
          <dd>{formatKm(ground.fromYouKm)}</dd>
        </div>
        {ground.usable && (
          <div className="flex justify-between gap-4">
            <dt className="flex items-center gap-1.5 text-muted-foreground">
              <Clock className="size-3.5" />
              Reported
            </dt>
            <dd className={ground.isStale ? "text-amber-300" : ""}>
              {formatAge(ground.age)}
              {reported && ` · ${reported}`}
            </dd>
          </div>
        )}
      </dl>
    </div>
  );
}

export function GroundNotes({ ground }) {
  if (!ground.private && ground.cricket) return null;
  return (
    <p className="flex items-start gap-1.5 text-xs text-muted-foreground">
      <MapPin className="mt-0.5 size-3.5 shrink-0" />
      <span className="text-pretty">
        {!ground.cricket && "General sports ground, so check it suits cricket. "}
        {ground.private && "Private, so ask permission."}
      </span>
    </p>
  );
}
