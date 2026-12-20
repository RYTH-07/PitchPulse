import { ChevronDown, TriangleAlert, Trophy } from "lucide-react";
import { AirRing } from "@/components/AirRing";
import { GroundActions } from "@/components/GroundActions";
import { Freshness } from "@/components/Freshness";
import { Facts, GroundNotes } from "@/components/Facts";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Card } from "@/components/ui/card";
import { bandColor, bandOf, CONFIDENCE, formatAge, formatKm, sentence, splitName } from "@/lib/air";

// The headline depends on how clean the air is, not only on which ground ranked first.
const TONE = {
  go: { word: "Good to play", title: "Best ground now", Icon: Trophy, card: "border-emerald-500/30 bg-emerald-500/[0.06]", head: "text-emerald-300", beam: ["#34d399", "#059669"] },
  caution: { word: "Play with care", title: "Best option right now", Icon: Trophy, card: "border-amber-500/30 bg-amber-500/[0.06]", head: "text-amber-300", beam: ["#fbbf24", "#d97706"] },
  avoid: { word: "Better to skip", title: "Not a good time to play", Icon: TriangleAlert, card: "border-red-500/30 bg-red-500/[0.06]", head: "text-red-300", beam: ["#f87171", "#b91c1c"] },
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
      <div className="flex flex-col items-center gap-5 text-center sm:flex-row sm:items-center sm:gap-7 sm:text-left">
        <AirRing value={best.pm25} color={bandColor(best.category)} word={tone.word} />

        <div className="min-w-0 space-y-2">
          <p className={`text-sm font-medium ${tone.head}`}>{tone.title}</p>
          <p className={`text-3xl font-bold leading-none sm:text-4xl ${tone.head}`}>{tone.word}</p>
          <div>
            {data.verdict === "avoid" && <p className="text-xs text-muted-foreground">Most reliable reading:</p>}
            <h3 className="text-balance text-xl font-semibold leading-tight">{title}</h3>
            {locality && <p className="mt-0.5 text-sm text-muted-foreground">{locality}</p>}
          </div>
          <div className="flex flex-wrap justify-center gap-1.5 sm:justify-start">
            <Badge className={band.badge}>{sentence(best.category)}</Badge>
            <Badge className={confidence.badge}>{confidence.label}</Badge>
          </div>
        </div>
      </div>

      <Freshness ground={best} best={best} staleAfter={data.staleAfterMin} />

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

      <details className="group text-sm">
        <summary className="flex min-h-11 cursor-pointer items-center justify-between text-muted-foreground">
          Why this ground &amp; station details
          <ChevronDown className="size-4 transition-transform group-open:rotate-180" aria-hidden />
        </summary>
        <div className="space-y-3 pb-2">
          <p className="text-pretty text-muted-foreground">{best.why} {best.confidenceReason}</p>
          <Facts ground={best} fromLabel={fromLabel} />
          <GroundNotes ground={best} />
        </div>
      </details>

      <div className="space-y-3 border-t border-white/10 pt-3">
        <Notes warnings={data.warnings} />
        <GroundActions ground={best} heading={tone.title} />
      </div>
    </Card>
  );
}
