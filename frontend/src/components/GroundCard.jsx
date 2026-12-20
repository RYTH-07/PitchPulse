import { ChevronDown } from "lucide-react";
import { GroundActions } from "@/components/GroundActions";
import { Freshness } from "@/components/Freshness";
import { Facts, GroundNotes } from "@/components/Facts";
import { Badge } from "@/components/ui/badge";
import { Card, CardFooter } from "@/components/ui/card";
import { verdictStyle } from "@/lib/profiles";
import { bandColor, bandOf, CONFIDENCE, formatKm, sentence, splitName, venueBadges } from "@/lib/air";

export function GroundCard({ ground, fromLabel, profile, best, staleAfter }) {
  const { title, locality } = splitName(ground);
  const band = bandOf(ground.category);
  const confidence = CONFIDENCE[ground.confidence] ?? CONFIDENCE.none;
  const where = ground.details?.address || ground.details?.locality || locality;
  const heading = /^cricket ground$/i.test(title) && locality ? `${title}, ${locality}` : title;
  const badges = venueBadges(ground.details);

  return (
    <Card className="h-full border-l-4" style={{ borderLeftColor: ground.usable ? bandColor(ground.category) : "rgba(255,255,255,0.1)" }}>
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <h3 className="text-balance font-semibold leading-snug">{heading}</h3>
          {where && <p className="mt-0.5 line-clamp-2 text-pretty text-sm text-muted-foreground">{where}</p>}
          {badges.length > 0 && (
            <div className="mt-2 flex flex-wrap gap-1.5">
              {badges.map((label) => (
                <Badge key={label} variant="outline" className="border-white/15 text-xs text-slate-300">{label}</Badge>
              ))}
            </div>
          )}
        </div>
        {ground.usable && (
          <p className={`shrink-0 text-right text-3xl font-bold tabular-nums leading-none ${band.text}`}>
            {ground.pm25}
            <span className="mt-1 block text-xs font-normal text-muted-foreground">µg/m³</span>
          </p>
        )}
      </div>

      <div className="flex flex-wrap items-center gap-2">
        {ground.usable ? (
          <>
            <Badge variant="secondary">{ground.tiedRank ? `Tied for #${ground.tiedRank}` : `#${ground.rank}`}</Badge>
            <Badge className={band.badge}>{sentence(ground.category)}</Badge>
            <Badge className={confidence.badge}>{confidence.label}</Badge>
            {profile && ground.fit?.[profile.id] && (
              <Badge className={verdictStyle(ground.fit[profile.id]).badge}>
                {verdictStyle(ground.fit[profile.id]).label} · {profile.label}
              </Badge>
            )}
          </>
        ) : (
          <Badge className="border-white/15 text-slate-300">Not enough data</Badge>
        )}
      </div>

      <Freshness ground={ground} best={best} staleAfter={staleAfter} />
      {!ground.usable && <p className="text-pretty text-sm text-muted-foreground">{ground.confidenceReason}</p>}
      <GroundNotes ground={ground} />

      {Number.isFinite(ground.fromYouKm) && (
        <p className="text-sm tabular-nums text-muted-foreground">
          {formatKm(ground.fromYouKm)} {fromLabel.toLowerCase()}
        </p>
      )}

      <CardFooter className="space-y-3">
        <details className="group text-sm">
          <summary className="flex min-h-11 cursor-pointer list-none items-center justify-between text-muted-foreground [&::-webkit-details-marker]:hidden">
            Station details
            <ChevronDown className="size-4 transition-transform group-open:rotate-180" />
          </summary>
          <div className="pt-2">
            <Facts ground={ground} fromLabel={fromLabel} />
          </div>
        </details>
        <GroundActions ground={ground} />
      </CardFooter>
    </Card>
  );
}
