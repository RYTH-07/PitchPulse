import { useReducedMotion } from "motion/react";
import { useLightMotion } from "@/hooks/useLightMotion";
import { NumberTicker } from "@/components/magicui/number-ticker";

// Animated PM2.5 number. Screen readers get the real value, never a half-counted one.
export function Reading({ value }) {
  const reduced = useReducedMotion();
  const light = useLightMotion();
  if (reduced || light) return value;
  const decimals = Math.min(2, String(value).split(".")[1]?.length ?? 0);
  return (
    <>
      <span className="sr-only">{value}</span>
      <NumberTicker aria-hidden="true" value={value} decimalPlaces={decimals} className="tracking-tight text-inherit dark:text-inherit" />
    </>
  );
}
