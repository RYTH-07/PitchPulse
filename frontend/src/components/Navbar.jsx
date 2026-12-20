import { RefreshCw, Wind } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { IS_LIVE } from "@/lib/api";

const LINKS = [
  { href: "#search", label: "Search" },
  { href: "#grounds", label: "Grounds" },
  { href: "#compare", label: "Compare" },
];

export function Navbar({ loading, onRefresh, updated, links = LINKS }) {
  return (
    <header className="sticky top-0 z-30 border-b border-white/10 bg-background/80 backdrop-blur-md">
      <div className="mx-auto flex h-16 max-w-5xl items-center justify-between gap-2 px-4 sm:px-6">
        <a href="#top" className="flex min-h-11 items-center gap-2 whitespace-nowrap">
          <Wind className="size-5 text-emerald-400" />
          <span className="text-lg font-semibold tracking-tight">PitchPulse</span>
        </a>

        <nav aria-label="Sections" className="hidden gap-6 text-sm text-muted-foreground md:flex">
          {links.map((link) => (
            <a key={link.href} href={link.href} className="hover:text-foreground">
              {link.label}
            </a>
          ))}
        </nav>

        <div className="flex items-center gap-2">
          {updated && (
            <Badge title={IS_LIVE ? "Live API" : "Local backend"} className="text-emerald-300 max-sm:hidden">
              {updated}
            </Badge>
          )}
          <Button variant="outline" onClick={onRefresh} disabled={loading} aria-label="Refresh readings" className="size-11 p-0">
            <RefreshCw className={loading ? "animate-spin" : ""} />
          </Button>
        </div>
      </div>
    </header>
  );
}
