import { BarChart3, LayoutDashboard, Map, RefreshCw, Trophy, Wind } from "lucide-react";
import { Dock, DockIcon } from "@/components/magicui/dock";
import { Button } from "@/components/ui/button";

const LINKS = [
  { href: "#overview", label: "Overview", icon: LayoutDashboard },
  { href: "#grounds", label: "Grounds", icon: Trophy },
  { href: "#compare", label: "Compare", icon: BarChart3 },
  { href: "#map", label: "Map", icon: Map },
];

export function Navbar({ isSample, loading, onRefresh }) {
  return (
    <>
      <header className="glass sticky top-0 z-30 border-x-0 border-t-0">
        <div className="mx-auto flex max-w-6xl items-center justify-between gap-3 px-4 py-3 sm:px-6">
          <a href="#overview" className="flex items-center gap-2.5">
            <span className="neu flex h-10 w-10 items-center justify-center rounded-xl text-emerald-400">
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
            <Button
              variant="outline"
              size="sm"
              onClick={onRefresh}
              disabled={loading}
              aria-label="Refresh readings"
              className="h-10 min-w-10"
            >
              <RefreshCw className={loading ? "animate-spin" : ""} />
              <span className="hidden sm:inline">Refresh</span>
            </Button>
          </div>
        </div>
      </header>

      {/* Thumb-friendly navigation on phones */}
      <nav aria-label="Sections" className="fixed inset-x-0 bottom-[calc(0.75rem+env(safe-area-inset-bottom))] z-[1100] md:hidden">
        <Dock disableMagnification iconSize={48} className="glass mt-0 h-16 gap-3 bg-[#141a18]/80 px-3">
          {LINKS.map(({ href, label, icon: Icon }) => (
            <DockIcon key={href} className="neu">
              <a href={href} aria-label={label} className="flex h-9 w-9 flex-col items-center justify-center gap-0.5">
                <Icon className="h-4 w-4 text-emerald-300" />
                <span className="text-[8px] leading-none text-muted-foreground">{label}</span>
              </a>
            </DockIcon>
          ))}
        </Dock>
      </nav>
    </>
  );
}
