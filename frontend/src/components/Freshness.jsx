import { Clock, TriangleAlert } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { formatAgo, formatKm, trustNote } from "@/lib/air";

// When the reading was taken and how far the station is. Always visible, not hidden in a details box.
const MAX_AGE_MIN = 180; // the backend ignores readings older than this

export function Freshness({ ground, best, staleAfter = 120 }) {
  if (!ground.usable) return null;
  const old = ground.isStale;
  const tone = old ? "text-amber-300" : ground.age <= 60 ? "text-emerald-300" : "text-slate-300";
  const note = trustNote(ground, best);
  const share = Math.min(Math.max(ground.age / MAX_AGE_MIN, 0.03), 1);
  const color = ground.age <= staleAfter / 2 ? "#34d399" : old ? "#fb923c" : "#facc15";

  return (
    <div className="space-y-1.5">
      <p className={`flex flex-wrap items-center gap-x-2 gap-y-1 text-sm tabular-nums ${tone}`}>
        <Clock className="size-4 shrink-0" />
        <span>Reported {formatAgo(ground.age)}</span>
        <span className="text-muted-foreground">· station {formatKm(ground.distanceKm)} away</span>
        {old && <Badge className="border-amber-500/40 bg-amber-500/10 text-amber-300">Old reading</Badge>}
      </p>
      {Number.isFinite(ground.age) && (
        <div
          role="img"
          aria-label={`Reading is ${Math.round(ground.age)} minutes old. Stale after ${staleAfter} minutes.`}
          className="relative h-1.5 rounded-full bg-white/10"
        >
          <div className="h-full rounded-full" style={{ width: `${share * 100}%`, background: color }} />
          <div
            className="absolute -top-0.5 h-2.5 w-px bg-white/40"
            style={{ left: `${Math.min((staleAfter / MAX_AGE_MIN) * 100, 100)}%` }}
            title={`Stale after ${Math.round(staleAfter / 60)} h`}
          />
        </div>
      )}
      {note && (
        <p className="flex items-start gap-1.5 text-xs text-amber-200">
          <TriangleAlert className="mt-0.5 size-3.5 shrink-0" />
          <span className="text-pretty">{note}</span>
        </p>
      )}
    </div>
  );
}
