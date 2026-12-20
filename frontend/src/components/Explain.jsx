import { useId, useState } from "react";
import { CircleAlert, CircleCheck, CircleHelp, CircleX, ShieldQuestion } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { CONFIDENCE, formatAgo, splitName } from "@/lib/air";

const ICON = {
  pass: { Icon: CircleCheck, tone: "text-emerald-300" },
  warn: { Icon: CircleAlert, tone: "text-amber-300" },
  fail: { Icon: CircleX, tone: "text-red-300" },
  info: { Icon: CircleHelp, tone: "text-sky-300" },
};

function Step({ title, detail, status }) {
  const { Icon, tone } = ICON[status] ?? ICON.info;
  return (
    <li className="flex items-start gap-2.5">
      <Icon className={`mt-0.5 size-4 shrink-0 ${tone}`} aria-hidden />
      <div className="min-w-0 text-sm">
        <p className="font-medium">{title}</p>
        <p className="text-pretty text-muted-foreground">{detail}</p>
      </div>
    </li>
  );
}

function Heading({ children }) {
  return <h3 className="text-xs font-semibold uppercase tracking-wide text-muted-foreground">{children}</h3>;
}

// "Explain this verdict": every number here was written by the backend (explain.py). Nothing is worked out in the browser
// except how old each reading is right now.
export function Explain({ explain, grounds, profile, staleAfter = 120 }) {
  const [open, setOpen] = useState(false);
  const panel = useId();
  if (!explain) return null;

  const byName = new Map(grounds.map((g) => [g.ground, g]));
  const fresh = grounds.filter((g) => g.usable);
  const rule = explain.verdictRules?.[profile.id];

  return (
    <div className="space-y-3">
      <Button
        type="button"
        variant="outline"
        className="h-11 w-full justify-center gap-2"
        aria-expanded={open}
        aria-controls={panel}
        onClick={() => setOpen((v) => !v)}
      >
        <ShieldQuestion className="size-4" aria-hidden />
        {open ? "Hide explanation" : "Explain this verdict"}
      </Button>

      {open && (
        <Card id={panel} className="space-y-5">
          <p className="text-pretty text-sm font-medium">{explain.headline}</p>

          <section className="space-y-3">
            <Heading>How this was decided</Heading>
            <ul className="space-y-3">
              {explain.steps.map((step) => <Step key={step.title} {...step} />)}
              {rule && <Step title={`Verdict rule: ${profile.label}`} detail={rule} status="info" />}
            </ul>
          </section>

          {explain.lost.length > 0 && (
            <section className="space-y-3">
              <Heading>Why the other grounds ranked lower</Heading>
              <ul className="space-y-3">
                {explain.lost.map((l) => {
                  const g = byName.get(l.ground);
                  const confidence = CONFIDENCE[l.confidence] ?? CONFIDENCE.none;
                  return (
                    <li key={l.ground} className="space-y-1 text-sm">
                      <p className="flex flex-wrap items-center gap-x-2 gap-y-1">
                        <span className="font-medium">{g ? splitName(g).title : l.ground}</span>
                        {g && splitName(g).locality && <span className="text-xs text-muted-foreground">{splitName(g).locality}</span>}
                        {l.pm25 !== null && <span className="tabular-nums text-muted-foreground">{l.pm25} µg/m³</span>}
                        <Badge className={confidence.badge}>{confidence.label}</Badge>
                      </p>
                      <p className="text-pretty text-muted-foreground">{l.reason}</p>
                    </li>
                  );
                })}
              </ul>
            </section>
          )}

          {fresh.length > 0 && (
            <section className="space-y-3">
              <Heading>How fresh each reading is</Heading>
              <ul className="space-y-2.5">
                {fresh.map((g) => {
                  const stale = g.age > staleAfter;
                  const share = Math.min(Math.max(g.age / staleAfter, 0.03), 1);
                  const color = stale ? "#f87171" : g.age > staleAfter / 2 ? "#fbbf24" : "#34d399";
                  return (
                    <li key={g.ground} className="grid grid-cols-[minmax(0,1fr)_auto] items-center gap-x-3 gap-y-1 text-xs">
                      <span className="truncate">{splitName(g).title}{splitName(g).locality ? ` · ${splitName(g).locality}` : ""}</span>
                      <span className={`tabular-nums ${stale ? "text-red-300" : "text-muted-foreground"}`}>
                        {stale ? "Stale · " : ""}{formatAgo(g.age)}
                      </span>
                      <div
                        role="img"
                        aria-label={`${Math.round(g.age)} minutes old; stale after ${staleAfter} minutes`}
                        className="col-span-2 h-1.5 rounded-full bg-white/10"
                      >
                        <div className="h-full rounded-full" style={{ width: `${share * 100}%`, background: color }} />
                      </div>
                    </li>
                  );
                })}
              </ul>
              <p className="text-xs text-muted-foreground">A reading counts as stale after {Math.round(staleAfter / 60)} hours.</p>
            </section>
          )}

          <section className="space-y-2">
            <Heading>About this data</Heading>
            <ul className="space-y-1 text-xs text-muted-foreground">
              {explain.dataQuality.map((line) => <li key={line} className="text-pretty">{line}</li>)}
            </ul>
          </section>
        </Card>
      )}
    </div>
  );
}
