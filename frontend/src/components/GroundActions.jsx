import { useState } from "react";
import { MapPin, Navigation, Share2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { directionsLink, mapLink, shareText } from "@/lib/air";

const LINK = "inline-flex h-11 items-center gap-2 rounded-lg border border-white/15 px-3 text-sm font-medium hover:bg-white/[0.06] focus-visible:outline-none focus-visible:ring-3 focus-visible:ring-ring/50";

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
      <div className="flex flex-wrap gap-2">
        <a href={directionsLink(ground)} target="_blank" rel="noreferrer" className={LINK}>
          <Navigation className="size-4" />
          Directions
        </a>
        <Button variant="outline" onClick={share} className="h-11 gap-2 px-3">
          <Share2 />
          Share
        </Button>
        <a href={mapLink(ground)} target="_blank" rel="noreferrer" className={LINK}>
          <MapPin className="size-4" />
          Map
        </a>
      </div>
      <p role="status" className="min-h-4 text-xs text-muted-foreground">{status}</p>
    </div>
  );
}
