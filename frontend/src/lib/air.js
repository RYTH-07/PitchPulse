// Category names come from the backend (comparison.py PM25_BANDS); colours are only styling.
const BANDS = {
  good: { badge: "border-emerald-500/40 bg-emerald-500/10 text-emerald-300", bar: "bg-emerald-400", text: "text-emerald-300" },
  moderate: { badge: "border-yellow-500/40 bg-yellow-500/10 text-yellow-300", bar: "bg-yellow-400", text: "text-yellow-300" },
  "unhealthy for sensitive groups": { badge: "border-orange-500/40 bg-orange-500/10 text-orange-300", bar: "bg-orange-400", text: "text-orange-300" },
  unhealthy: { badge: "border-red-500/40 bg-red-500/10 text-red-300", bar: "bg-red-400", text: "text-red-300" },
  "very unhealthy": { badge: "border-fuchsia-500/40 bg-fuchsia-500/10 text-fuchsia-300", bar: "bg-fuchsia-400", text: "text-fuchsia-300" },
  hazardous: { badge: "border-rose-500/40 bg-rose-500/10 text-rose-300", bar: "bg-rose-500", text: "text-rose-300" },
};
const NO_BAND = { badge: "border-white/15 bg-white/5 text-slate-300", bar: "bg-slate-500", text: "text-slate-300" };

export const bandOf = (category) => BANDS[category] ?? NO_BAND;

export const CONFIDENCE = {
  high: { label: "High confidence", badge: "border-emerald-500/40 text-emerald-300" },
  medium: { label: "Medium confidence", badge: "border-sky-500/40 text-sky-300" },
  low: { label: "Low confidence", badge: "border-amber-500/40 text-amber-300" },
  none: { label: "No reading", badge: "border-white/15 text-slate-300" },
};

export const sentence = (text) => (text ? text.charAt(0).toUpperCase() + text.slice(1) : "");

export function formatAge(minutes) {
  if (!Number.isFinite(minutes)) return "Age not available";
  const m = Math.max(0, Math.round(minutes));
  if (m < 60) return `${m}m old`;
  if (m < 1440) return `${Math.floor(m / 60)}h ${m % 60}m old`;
  return `${Math.floor(m / 1440)}d ${Math.floor((m % 1440) / 60)}h old`;
}

export const formatKm = (km) => (Number.isFinite(km) ? `${km} km` : "n/a");

export function formatTime(iso) {
  const date = new Date(iso ?? "");
  return Number.isNaN(date.getTime()) ? "" : date.toLocaleTimeString([], { hour: "numeric", minute: "2-digit" });
}

// The backend writes "Cricket Ground — Koramangala" into the name; show the area on its own line.
export function splitName(ground) {
  const locality = ground.locality || "";
  const suffix = ` \u2014 ${locality}`;
  if (locality && ground.ground.endsWith(suffix)) {
    return { title: ground.ground.slice(0, -suffix.length), locality };
  }
  return { title: ground.ground, locality };
}

export const BAND_COLOR = {
  good: "#34d399", moderate: "#facc15", "unhealthy for sensitive groups": "#fb923c",
  unhealthy: "#f87171", "very unhealthy": "#e879f9", hazardous: "#fb7185",
};
export const bandColor = (category) => BAND_COLOR[category] ?? "#64748b";

// A plain link that opens in whatever maps app the teammate has (used in shared messages)
export const placeLink = (g) => `https://www.google.com/maps/search/?api=1&query=${g.lat},${g.lon}`;

export const directionsLink = (g) => `https://www.google.com/maps/dir/?api=1&destination=${g.lat},${g.lon}`;

// Plain text for the team chat. Only says what the data says.
export function shareText(g, heading) {
  const { title, locality } = splitName(g);
  const lines = [`${heading ? `${heading}: ` : ""}${title}${locality ? ` (${locality})` : ""}`];
  if (g.usable && Number.isFinite(g.pm25)) lines.push(`PM2.5 ${g.pm25} µg/m³${g.category ? `, ${sentence(g.category)}` : ""}`);
  if (Number.isFinite(g.fromYouKm)) lines.push(`${g.fromYouKm} km away`);
  lines.push(placeLink(g));
  return lines.join("\n");
}

const ACCESS = { yes: "Public", public: "Public", permissive: "Open to public", private: "Private", members: "Members", club: "Club", customers: "Customers" };
const titleCase = (text) => text.replace(/[_;]+/g, " ").replace(/\b\w/g, (c) => c.toUpperCase());

// Badges come only from what the place data says about the venue; nothing is guessed.
export function venueBadges(details) {
  if (!details) return [];
  const { venueType, tags = {} } = details;
  const badges = [];
  if (venueType && venueType !== "Cricket Ground") badges.push(venueType);
  if (tags.surface) badges.push(titleCase(tags.surface));
  if (ACCESS[tags.access]) badges.push(ACCESS[tags.access]);
  if (tags.lit === "yes") badges.push("Floodlit");
  if (tags.operator) badges.push(tags.operator);
  return badges;
}

// Adds display-only fields. Order and ranking stay exactly as the backend sent them.
export function annotate(grounds, minutesSinceFetch) {
  const usable = grounds.filter((g) => g.status === "ok" && Number.isFinite(g.pm25));
  const tieKey = (g) => `${g.confidence}|${g.pm25}`;

  return grounds.map((g) => {
    const isUsable = usable.includes(g);
    const tied = isUsable ? usable.filter((u) => tieKey(u) === tieKey(g)) : [];
    return {
      ...g,
      usable: isUsable,
      age: Number.isFinite(g.ageMinutes) ? g.ageMinutes + minutesSinceFetch : null,
      tiedRank: tied.length > 1 ? Math.min(...tied.map((u) => u.rank)) : null,
      sharesStation: isUsable && g.stationId != null && usable.some((u) => u !== g && u.stationId === g.stationId),
    };
  });
}

// "12 min ago", "3h 5m ago". Used for the always-visible freshness line.
export function formatAgo(minutes) {
  if (!Number.isFinite(minutes)) return "time unknown";
  const m = Math.max(0, Math.round(minutes));
  if (m < 1) return "just now";
  if (m < 60) return `${m} min ago`;
  if (m < 1440) return `${Math.floor(m / 60)}h ${m % 60}m ago`;
  return `${Math.floor(m / 1440)}d ${Math.floor((m % 1440) / 60)}h ago`;
}

const TIER = { high: 0, medium: 0, low: 1, none: 2 }; // same grouping as the backend ranking

// Why a reading deserves less trust, in words, from the numbers the backend sent. null when it is solid.
export function trustNote(ground, best) {
  if (!ground.usable) return null;
  const reasons = [];
  if (ground.distanceKm > 3) reasons.push(`the station is ${ground.distanceKm} km away`);
  if (ground.isStale || ground.age > 120) reasons.push(`the reading is ${formatAgo(ground.age).replace(" ago", "")} old`);
  const cleanerButWeaker =
    best && ground.ground !== best.ground && ground.pm25 < best.pm25 && (TIER[ground.confidence] ?? 2) > (TIER[best.confidence] ?? 0);
  if (reasons.length === 0 && !cleanerButWeaker) return null;
  const why = reasons.join(" and ") || "its reading is less reliable";
  if (cleanerButWeaker) {
    return `Lower number than ${splitName(best).title}, but ${why}, so we trust it less.`;
  }
  return `${sentence(why)}, so treat this number with caution.`;
}
