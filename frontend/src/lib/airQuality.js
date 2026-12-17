export function getPm25Status(pm25) {
  if (pm25 === null || pm25 === undefined || Number.isNaN(pm25)) {
    return {
      label: "No Data",
      advice: "Insufficient data to recommend practice.",
      badgeClass: "bg-zinc-800 text-zinc-300 border-zinc-700",
      barClass: "bg-zinc-600",
      percent: 0,
    };
  }

  if (pm25 <= 35) {
    return {
      label: "Good for Practice",
      advice: "Clear air conditions for outdoor nets and matches.",
      badgeClass: "bg-emerald-950/80 text-emerald-300 border-emerald-700/50",
      barClass: "bg-emerald-500",
      percent: Math.min(100, Math.round((pm25 / 120) * 100)),
    };
  }

  if (pm25 <= 55) {
    return {
      label: "Moderate",
      advice: "Suitable for most players; monitor sensitive teammates.",
      badgeClass: "bg-amber-950/80 text-amber-300 border-amber-700/50",
      barClass: "bg-amber-400",
      percent: Math.min(100, Math.round((pm25 / 120) * 100)),
    };
  }

  return {
    label: "Elevated PM2.5",
    advice: "Consider shorter drills, indoor nets, or a cleaner ground.",
    badgeClass: "bg-rose-950/80 text-rose-300 border-rose-700/50",
    barClass: "bg-rose-500",
    percent: Math.min(100, Math.round((pm25 / 120) * 100)),
  };
}

export function formatTime(isoString) {
  if (!isoString) return "—";
  const date = new Date(isoString);
  if (Number.isNaN(date.getTime())) return "—";
  return date.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
}
