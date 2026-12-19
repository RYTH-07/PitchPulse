import { useState } from "react";
import { MapPin, Navigation, Share2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { directionsLink, shareText } from "@/lib/air";
import { focusGround, MAP_ENABLED } from "@/lib/mapFocus";

const LINK = "inline-flex h-11 min-w-0 items-center justify-center gap-1.5 rounded-lg border border-white/15 px-3 text-sm font-medium hover:bg-white/[0.06] focus-visible:outline-none focus-visible:ring-3 focus-visible:ring-ring/50";

// Directions, share (for the team chat) and the map. Share uses the phone's share sheet, else copies the text.
export function GroundActions({ ground, heading }) {
  const [status, setStatus] = useState("");

  async function share() {
    const text = shareText(ground, heading);
    try {
      if (navigator.share) {
        await navigator.share({ title: "PitchPulse", text });
        return;
      }
      await navigator.clipboard.writeText(text);
      setStatus("Copied to clipboard");
    } catch (error) {
      if (error?.name === "AbortError") return; // the person closed the share sheet
      setStatus("Could not share from this browser");
    }
    setTimeout(() => setStatus(""), 2500);
  }

  return (
    <div className="space-y-1.5">
      <div className={`grid gap-2 ${MAP_ENABLED ? "grid-cols-3" : "grid-cols-2"}`}>
        <a href={directionsLink(ground)} target="_blank" rel="noreferrer" className={LINK}>
          <Navigation className="size-4" />
          Directions
        </a>
        <Button variant="outline" onClick={share} className="h-11 min-w-0 gap-1.5 px-2">
          <Share2 />
          Share
        </Button>
        {MAP_ENABLED && (
          <Button variant="outline" onClick={() => focusGround(ground.ground)} className="h-11 min-w-0 gap-1.5 px-2">
            <MapPin />
            Map
          </Button>
        )}
      </div>
      <p role="status" className="min-h-4 text-xs text-muted-foreground">{status}</p>
    </div>
  );
}
