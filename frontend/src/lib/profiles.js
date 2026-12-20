import { HeartPulse, Smile, Target, Trophy, Zap } from "lucide-react";

// Labels and icons live here; the limits (goMax, avoidAbove) always come from the backend (data_logic/profiles.py).
export const PROFILES = [
  { id: "casual", label: "Casual play", Icon: Smile },
  { id: "practice", label: "Practice & nets", Icon: Target },
  { id: "match", label: "Match play", Icon: Trophy },
  { id: "fitness", label: "Fitness & drills", Icon: Zap },
  { id: "sensitive", label: "Juniors & sensitive", Icon: HeartPulse },
];
export const DEFAULT_PROFILE = "practice";

export const VERDICT = {
  go: { label: "Good to play", short: "Good", badge: "border-emerald-500/40 bg-emerald-500/10 text-emerald-300", bar: "bg-emerald-400", hex: "#34d399" },
  caution: { label: "Play with care", short: "Caution", badge: "border-amber-500/40 bg-amber-500/10 text-amber-300", bar: "bg-amber-400", hex: "#fbbf24" },
  avoid: { label: "Better to skip", short: "Skip", badge: "border-red-500/40 bg-red-500/10 text-red-300", bar: "bg-red-400", hex: "#f87171" },
};
export const NO_VERDICT = { label: "No verdict", short: "n/a", badge: "border-white/15 bg-white/5 text-slate-300", bar: "bg-slate-500", hex: "#64748b" };

export const verdictStyle = (verdict) => VERDICT[verdict] ?? NO_VERDICT;

// Same rule as the backend's verdict_for_value, for colouring forecast hours without another request.
export function verdictOf(pm25, limits) {
  if (!Number.isFinite(pm25) || !limits) return "unknown";
  if (pm25 > limits.avoidAbove) return "avoid";
  return pm25 > limits.goMax ? "caution" : "go";
}

const clock = (hour) => `${hour % 12 || 12} ${hour % 24 < 12 ? "AM" : "PM"}`;
export const formatHour = clock;
export const formatWindow = (w) => `${w.dayLabel} ${clock(w.startHour)} – ${clock(w.endHour)}`;
