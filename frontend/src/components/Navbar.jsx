import { RefreshCw, Wind } from "lucide-react";
import { Button } from "@/components/ui/button";

const LINKS = [
  { href: "#overview", label: "Overview" },
  { href: "#grounds", label: "Grounds" },
  { href: "#map", label: "Map" },
];

export function Navbar({ isSample, loading, onRefresh }) {
  return (
    <header className="sticky top-0 z-20 border-b border-border bg-background/85 backdrop-blur-md">
      <div className="mx-auto flex max-w-6xl items-center justify-between gap-3 px-4 py-3 sm:px-6">
        <a href="#overview" className="flex items-center gap-3">
          <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-primary/20 text-emerald-400 ring-1 ring-primary/40">
            <Wind className="h-5 w-5" />
          </span>
          <span className="text-lg font-semibold tracking-tight">Pitch Pulse</span>
        </a>

        <nav className="hidden gap-6 text-sm text-muted-foreground md:flex">
          {LINKS.map((link) => (
            <a key={link.href} href={link.href} className="transition-colors hover:text-foreground">
              {link.label}
            </a>
          ))}
        </nav>

        <div className="flex items-center gap-2">
          <span
            className={`rounded-full border px-2.5 py-1 text-xs font-medium ${
              isSample
                ? "border-amber-700/50 bg-amber-950/60 text-amber-300"
                : "border-emerald-700/50 bg-emerald-950/60 text-emerald-300"
            }`}
          >
            {isSample ? "Sample data" : "Live API"}
          </span>
          <Button variant="outline" size="sm" onClick={onRefresh} disabled={loading} aria-label="Refresh readings">
            <RefreshCw className={loading ? "animate-spin" : ""} />
            <span className="hidden sm:inline">Refresh</span>
          </Button>
        </div>
      </div>
    </header>
  );
}
