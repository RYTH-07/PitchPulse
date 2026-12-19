import { lazy, Suspense, useEffect, useRef, useState } from "react";
import { Card, CardDescription, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { onMapFocus } from "@/lib/mapFocus";

const StationMap = lazy(() => import("@/components/StationMap"));

// The map library is large, so it only loads when this section nears the screen or a Map button is tapped.
export function MapSection({ grounds }) {
  const ref = useRef(null);
  const [show, setShow] = useState(false);

  useEffect(() => {
    const open = () => setShow(true);
    const stop = onMapFocus(open);
    const watcher = new IntersectionObserver(([entry]) => entry.isIntersecting && open(), { rootMargin: "400px" });
    if (ref.current) watcher.observe(ref.current);
    return () => {
      stop();
      watcher.disconnect();
    };
  }, []);

  return (
    <Card id="map" ref={ref} className="scroll-mt-20">
      <div className="space-y-1">
        <CardTitle>Map</CardTitle>
        <CardDescription>
          Dots are grounds, coloured by air quality. Rings are the stations they use, joined by a dashed line.
        </CardDescription>
      </div>
      {show ? (
        <Suspense fallback={<Skeleton className="h-80 w-full" />}>
          <StationMap grounds={grounds} />
        </Suspense>
      ) : (
        <Skeleton className="h-80 w-full" />
      )}
    </Card>
  );
}
