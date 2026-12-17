import { Marquee } from "@/components/magicui/marquee";
import { getPm25Status, hasReading } from "@/lib/airQuality";

export function Ticker({ grounds }) {
  return (
    <div aria-hidden="true" className="[mask-image:linear-gradient(to_right,transparent,black_10%,black_90%,transparent)]">
      <Marquee pauseOnHover className="p-0 [--duration:28s]">
        {grounds.filter(hasReading).map((g) => (
          <span key={g.ground} className="glass flex items-center gap-2 whitespace-nowrap rounded-full px-3 py-1.5 text-xs">
            <span className="h-2 w-2 rounded-full" style={{ background: getPm25Status(g.reading.pm25).color }} />
            {g.ground}
            <strong className="tabular-nums">{g.reading.pm25}</strong>
          </span>
        ))}
      </Marquee>
    </div>
  );
}
