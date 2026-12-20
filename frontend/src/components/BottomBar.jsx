import { useEffect, useState } from "react";
import { CalendarClock, CloudSun, List, Map as MapIcon, Scale, Trophy } from "lucide-react";

const ITEMS = [
  { id: "best", label: "Best", Icon: Trophy },
  { id: "forecast", label: "Forecast", Icon: CalendarClock },
  { id: "conditions", label: "Weather", Icon: CloudSun },
  { id: "compare", label: "Compare", Icon: Scale },
  { id: "grounds", label: "Grounds", Icon: List },
  { id: "map", label: "Map", Icon: MapIcon },
];

// Phone-only tab bar. Each tab jumps to a section; the tab for the section on screen is highlighted.
export function BottomBar({ ids }) {
  const items = ITEMS.filter((item) => ids.includes(item.id));
  const [active, setActive] = useState("best");

  useEffect(() => {
    let frame = 0;
    const update = () => {
      frame = 0;
      let current = items[0]?.id;
      for (const { id } of items) {
        const top = document.getElementById(id)?.getBoundingClientRect().top;
        if (top !== undefined && top <= window.innerHeight * 0.4) current = id;
      }
      setActive(current);
    };
    const onScroll = () => {
      if (!frame) frame = requestAnimationFrame(update);
    };
    update();
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => {
      window.removeEventListener("scroll", onScroll);
      cancelAnimationFrame(frame);
    };
  }, [items.map((item) => item.id).join()]);

  if (items.length < 2) return null;
  return (
    <nav aria-label="Sections" className="fixed inset-x-0 bottom-0 z-30 border-t border-white/10 bg-background/90 pb-[env(safe-area-inset-bottom)] backdrop-blur-md md:hidden">
      <ul className="mx-auto flex max-w-5xl">
        {items.map(({ id, label, Icon }) => (
          <li key={id} className="flex-1">
            <a
              href={`#${id}`}
              onClick={() => setActive(id)}
              aria-current={active === id ? "true" : undefined}
              className={`flex h-14 flex-col items-center justify-center gap-0.5 text-xs font-medium ${active === id ? "text-emerald-300" : "text-muted-foreground"}`}
            >
              <Icon className="size-5" />
              {label}
            </a>
          </li>
        ))}
      </ul>
    </nav>
  );
}
