import { TriangleAlert, Trophy } from "lucide-react";
import { BorderBeam } from "@/components/magicui/border-beam";
import { GroundActions } from "@/components/GroundActions";
import { Facts, GroundNotes } from "@/components/Facts";
import { Reading } from "@/components/Reading";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Card } from "@/components/ui/card";
import { useLightMotion } from "@/hooks/useLightMotion";
import { bandOf, CONFIDENCE, sentence, splitName } from "@/lib/air";

// Either the best ground, or an honest "no recommendation" guardrail
export function Verdict({ data, best, fromLabel }) {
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

  const band = bandOf(best.category);
  const confidence = CONFIDENCE[best.confidence] ?? CONFIDENCE.none;
  const { title, locality } = splitName(best);

  return (
    <Card className="relative overflow-hidden border-emerald-500/30 bg-emerald-500/[0.06]">
      {!light && <BorderBeam size={90} duration={10} colorFrom="#34d399" colorTo="#059669" />}

      <h2 className="flex items-center gap-2 text-base font-semibold text-emerald-300">
        <Trophy className="size-4" />
        Best ground now
      </h2>

      <div>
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
      <p className="text-pretty text-sm text-muted-foreground">
        {best.why} {best.confidenceReason}
      </p>

      <div className="space-y-3 border-t border-white/10 pt-3">
        <Facts ground={best} fromLabel={fromLabel} />
        <GroundNotes ground={best} />
        {data.warnings.map((warning) => (
          <p key={warning} className="flex items-start gap-1.5 text-xs text-amber-200">
            <TriangleAlert className="mt-0.5 size-3.5 shrink-0" />
            <span className="text-pretty">{warning}</span>
          </p>
        ))}
        <GroundActions ground={best} heading="Best ground now" />
      </div>
    </Card>
  );
}
