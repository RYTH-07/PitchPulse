import { TriangleAlert, Trophy } from "lucide-react";
import { BorderBeam } from "@/components/magicui/border-beam";
import { GroundActions } from "@/components/GroundActions";
import { Facts, GroundNotes } from "@/components/Facts";
import { Reading } from "@/components/Reading";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Card } from "@/components/ui/card";
import { useLightMotion } from "@/hooks/useLightMotion";
import { bandOf, CONFIDENCE, formatAge, formatKm, sentence, splitName } from "@/lib/air";

// The headline depends on how clean the air is, not only on which ground ranked first.
const TONE = {
  go: { title: "Best ground now", Icon: Trophy, card: "border-emerald-500/30 bg-emerald-500/[0.06]", head: "text-emerald-300", beam: ["#34d399", "#059669"] },
  caution: { title: "Best option right now", Icon: Trophy, card: "border-amber-500/30 bg-amber-500/[0.06]", head: "text-amber-300", beam: ["#fbbf24", "#d97706"] },
  avoid: { title: "Not a good time to practise", Icon: TriangleAlert, card: "border-red-500/30 bg-red-500/[0.06]", head: "text-red-300", beam: ["#f87171", "#b91c1c"] },
};

function Notes({ warnings }) {
  if (warnings.length === 0) return null;
  const [first, ...rest] = warnings;
  const line = (text) => (
    <p key={text} className="flex items-start gap-1.5 text-xs text-amber-200">
      <TriangleAlert className="mt-0.5 size-3.5 shrink-0" />
      <span className="text-pretty">{text}</span>
    </p>
  );
  return (
    <div className="space-y-2">
      {line(first)}
      {rest.length > 0 && (
        <details className="text-xs">
          <summary className="flex min-h-11 cursor-pointer items-center text-muted-foreground">More notes ({rest.length})</summary>
          <div className="space-y-2 pt-1">{rest.map(line)}</div>
        </details>
      )}
    </div>
  );
}

// Either the best ground, or an honest "no recommendation" guardrail
export function Verdict({ data, best, cleaner, fromLabel }) {
  const light = useLightMotion();
  if (!best) {
    return (
      <Alert variant="warning">
        <TriangleAlert />
        <div className="min-w-0 space-y-1">
          <AlertTitle>{data.summary}</AlertTitle>
          <AlertDescription>{data.advice}</AlertDescription>
          {data.warnings.map((warning) => (
            <AlertDescription key={warning} className="text-xs opacity-90">{warning}</AlertDescription>
          ))}
        </div>
      </Alert>
    );
  }

  const tone = TONE[data.verdict] ?? TONE.go;
  const band = bandOf(best.category);
  const confidence = CONFIDENCE[best.confidence] ?? CONFIDENCE.none;
  const { title, locality } = splitName(best);

  return (
    <Card className={`relative overflow-hidden ${tone.card}`}>
      {!light && <BorderBeam size={90} duration={10} colorFrom={tone.beam[0]} colorTo={tone.beam[1]} />}

      <h2 className={`flex items-center gap-2 text-base font-semibold ${tone.head}`}>
        <tone.Icon className="size-4" />
        {tone.title}
      </h2>

      <div>
        {data.verdict === "avoid" && <p className="text-xs text-muted-foreground">Most reliable reading:</p>}
        <h3 className="text-balance text-2xl font-bold leading-tight">{title}</h3>
        {locality && <p className="mt-1 text-sm text-muted-foreground">{locality}</p>}
      </div>

      <div className="flex items-end justify-between gap-3">
        <p className={`flex items-baseline gap-1.5 text-5xl font-bold tabular-nums ${band.text}`}>
          <Reading value={best.pm25} />
          <span className="text-sm font-normal text-muted-foreground">µg/m³</span>
        </p>
        <div className="flex flex-col items-end gap-1.5">
          <Badge className={band.badge}>{sentence(best.category)}</Badge>
          <Badge className={confidence.badge}>{confidence.label}</Badge>
        </div>
      </div>

      <p className="text-pretty text-sm">{data.advice}</p>

      {cleaner && (
        <div className="rounded-lg border border-amber-500/30 bg-amber-500/[0.06] p-3 text-sm">
          <p className="font-medium text-amber-200">Cleaner, but less certain</p>
          <p className="mt-0.5">
            {splitName(cleaner).title}: <span className="font-semibold tabular-nums">{cleaner.pm25}</span> µg/m³
          </p>
          <p className="text-xs tabular-nums text-muted-foreground">
            Station {formatKm(cleaner.distanceKm)} away · {formatAge(cleaner.age)}
          </p>
        </div>
      )}

      <details className="text-sm">
        <summary className="flex min-h-11 cursor-pointer items-center text-muted-foreground">Why this ground</summary>
        <p className="text-pretty pb-2 text-muted-foreground">{best.why} {best.confidenceReason}</p>
      </details>

      <div className="space-y-3 border-t border-white/10 pt-3">
        <Facts ground={best} fromLabel={fromLabel} />
        <GroundNotes ground={best} />
        <Notes warnings={data.warnings} />
        <GroundActions ground={best} heading={tone.title} />
      </div>
    </Card>
  );
}
