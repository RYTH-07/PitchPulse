import { LocateFixed, RefreshCw } from "lucide-react";
import { Button } from "@/components/ui/button";

// Phone-only action bar in the thumb zone. The navbar Refresh is hidden on phones.
export function BottomBar({ loading, locating, onLocate, onRefresh }) {
  return (
    <div className="fixed inset-x-0 bottom-0 z-30 border-t border-white/10 bg-background/90 pb-[env(safe-area-inset-bottom)] backdrop-blur-md md:hidden">
      <div className="mx-auto flex max-w-5xl gap-2 px-4 py-2">
        <Button variant="outline" onClick={onLocate} disabled={locating} className="h-12 flex-1 gap-2">
          <LocateFixed className={locating ? "animate-pulse" : ""} />
          {locating ? "Locating…" : "My location"}
        </Button>
        <Button onClick={onRefresh} disabled={loading || locating} aria-label="Refresh readings" className="h-12 flex-1 gap-2">
          <RefreshCw className={loading ? "animate-spin" : ""} />
          Refresh
        </Button>
      </div>
    </div>
  );
}
