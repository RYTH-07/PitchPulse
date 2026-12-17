import { RefreshCw, Wind } from "lucide-react";
import { Button } from "@/components/ui/button";

export function Navbar({ isSample, loading, onRefresh }) {
  return (
    <header className="sticky top-0 z-20 border-b border-border bg-background/85 backdrop-blur-md">
      <div className="mx-auto flex max-w-6xl items-center justify-between px-4 py-4 sm:px-6">
        <div className="flex items-center gap-3">
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-primary/20 text-emerald-400 ring-1 ring-primary/40">
            <Wind className="h-5 w-5" />
          </div>
          <div>
            <h1 className="text-lg font-semibold tracking-tight text-foreground">
              Pitch Pulse
            </h1>
            <p className="text-xs text-muted-foreground">
              Cricket Ground Air-Quality Analytics
            </p>
          </div>
        </div>

        <div className="flex items-center gap-3">
          <span
            className={`hidden rounded-full border px-2.5 py-1 text-xs font-medium sm:inline-flex ${
              isSample
                ? "border-amber-700/50 bg-amber-950/60 text-amber-300"
                : "border-emerald-700/50 bg-emerald-950/60 text-emerald-300"
            }`}
          >
            {isSample ? "Local Sample Data" : "Live API"}
          </span>

          <Button
            variant="outline"
            size="sm"
            onClick={onRefresh}
            disabled={loading}
            className="gap-2 border-border bg-card text-foreground hover:bg-accent"
          >
            <RefreshCw className={`h-3.5 w-3.5 ${loading ? "animate-spin" : ""}`} />
            <span>Refresh</span>
          </Button>
        </div>
      </div>
    </header>
  );
}
