export const STALE_AFTER_MINUTES = 120;

const LEVELS = [
  {
    max: 35,
    label: "Good for Practice",
    advice: "Clear air conditions for outdoor nets and matches.",
    color: "#34d399",
    badgeClass: "bg-emerald-950/80 text-emerald-300 border-emerald-700/50",
  },
  {
    max: 55,
    label: "Moderate",
    advice: "Suitable for most players; monitor sensitive teammates.",
    color: "#fbbf24",
    badgeClass: "bg-amber-950/80 text-amber-300 border-amber-700/50",
  },
  {
    max: Infinity,
    label: "Elevated PM2.5",
    advice: "Consider shorter drills, indoor nets, or a cleaner ground.",
    color: "#fb7185",
    badgeClass: "bg-rose-950/80 text-rose-300 border-rose-700/50",
  },
];

const NO_DATA = {
  label: "No Data",
  advice: "No reading available for this ground.",
  color: "#71717a",
  badgeClass: "bg-zinc-800 text-zinc-300 border-zinc-700",
};

export function hasReading(ground) {
  return Number.isFinite(ground?.reading?.pm25);
}

export function getPm25Status(pm25) {
  if (!Number.isFinite(pm25)) return NO_DATA;
  return LEVELS.find((level) => pm25 <= level.max);
}

export function prepareGrounds(grounds = []) {
  return grounds
    .map((ground) => {
      const measured = Date.parse(ground.reading?.measuredAt);
      const ageMinutes = Number.isNaN(measured)
        ? null
        : Math.max(0, Math.round((Date.now() - measured) / 60000));

      return {
        ...ground,
        ageMinutes,
        isStale: ageMinutes !== null && ageMinutes > STALE_AFTER_MINUTES,
        // The age written inside "reason" never updates, so remove it
        reason: ground.reason?.replace(/, \d+ min old\.$/, "."),
      };
    })
    .sort(
      (a, b) =>
        (hasReading(a) ? a.reading.pm25 : Infinity) -
        (hasReading(b) ? b.reading.pm25 : Infinity)
    );
}

export function formatAge(minutes) {
  if (minutes === null || minutes === undefined) return "Age unknown";
  if (minutes < 60) return `${minutes} min old`;
  const hours = Math.floor(minutes / 60);
  if (hours < 24) return `${hours} h ${minutes % 60} min old`;
  const days = Math.floor(hours / 24);
  return `${days} ${days === 1 ? "day" : "days"} old`;
}

export function formatDateTime(isoString) {
  const date = new Date(isoString ?? "");
  if (Number.isNaN(date.getTime())) return "—";
  return date.toLocaleString([], {
    day: "numeric",
    month: "short",
    hour: "2-digit",
    minute: "2-digit",
  });
}
