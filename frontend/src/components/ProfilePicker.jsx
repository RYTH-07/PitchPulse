import { Card } from "@/components/ui/card";
import { PROFILES } from "@/lib/profiles";

// "What are you playing?" Changes how strictly the air is judged. Limits come from the server response.
export function ProfilePicker({ profile, onChoose, limits, outdated }) {
  return (
    <Card id="profile" className="scroll-mt-20 gap-3 p-3 sm:p-4">
      <div className="flex flex-wrap items-baseline justify-between gap-x-3">
        <h2 className="text-sm font-semibold">What are you playing?</h2>
        {limits && (
          <p className="text-xs tabular-nums text-muted-foreground">
            Good up to {limits.goMax} · skip above {limits.avoidAbove} µg/m³
          </p>
        )}
      </div>
      {outdated && (
        <p role="alert" className="text-xs text-amber-200">
          The server is an older version, so activities do not change the verdict yet. Run or redeploy the updated backend.
        </p>
      )}
      <div role="radiogroup" aria-label="Activity" className="-mx-1 flex gap-2 overflow-x-auto px-1 pb-1 [scrollbar-width:none]">
        {PROFILES.map(({ id, label, Icon }) => {
          const on = id === profile;
          return (
            <button
              key={id}
              type="button"
              role="radio"
              aria-checked={on}
              onClick={() => onChoose(id)}
              className={`inline-flex h-11 shrink-0 items-center gap-2 rounded-full border px-4 text-sm font-medium outline-none transition-colors focus-visible:ring-3 focus-visible:ring-ring/50 ${
                on ? "border-emerald-400/60 bg-emerald-500/15 text-emerald-200" : "border-white/15 text-muted-foreground hover:text-foreground"
              }`}
            >
              <Icon className="size-4" />
              {label}
            </button>
          );
        })}
      </div>
    </Card>
  );
}
