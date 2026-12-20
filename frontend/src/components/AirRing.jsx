import { useEffect, useState } from "react";

const SIZE = 148;
const STROKE = 12;
const RADIUS = (SIZE - STROKE) / 2;
const CIRCUMFERENCE = 2 * Math.PI * RADIUS;
const SCALE_MAX = 150; // µg/m³ where the ring is full (the top of "unhealthy")

// The ring fills as PM2.5 rises. It draws once when the card appears.
export function AirRing({ value, color, word }) {
  const [drawn, setDrawn] = useState(false);
  useEffect(() => {
    const frame = requestAnimationFrame(() => setDrawn(true));
    return () => cancelAnimationFrame(frame);
  }, []);

  const share = Math.min(Math.max(value / SCALE_MAX, 0.04), 1);
  const offset = CIRCUMFERENCE * (1 - (drawn ? share : 0));

  return (
    <div
      role="img"
      aria-label={`PM2.5 ${value} micrograms per cubic metre, ${word}`}
      className="relative shrink-0"
      style={{ width: SIZE, height: SIZE, filter: `drop-shadow(0 0 18px ${color}55)` }}
    >
      <svg width={SIZE} height={SIZE} viewBox={`0 0 ${SIZE} ${SIZE}`} className="-rotate-90">
        <circle cx={SIZE / 2} cy={SIZE / 2} r={RADIUS} fill="none" stroke="rgba(255,255,255,0.08)" strokeWidth={STROKE} />
        <circle
          cx={SIZE / 2}
          cy={SIZE / 2}
          r={RADIUS}
          fill="none"
          stroke={color}
          strokeWidth={STROKE}
          strokeLinecap="round"
          strokeDasharray={CIRCUMFERENCE}
          strokeDashoffset={offset}
          className="transition-[stroke-dashoffset] duration-1000 ease-out motion-reduce:transition-none"
        />
      </svg>
      <div className="absolute inset-0 flex flex-col items-center justify-center">
        <span className="text-4xl font-bold tabular-nums leading-none" style={{ color }}>{value}</span>
        <span className="mt-1 text-xs text-muted-foreground">µg/m³ PM2.5</span>
      </div>
    </div>
  );
}
