import { NumberTicker } from "@/components/magicui/number-ticker";

// Animated number that keeps the same decimals as the real value
export function Reading({ value, className, style }) {
  const decimals = Math.min(2, String(value).split(".")[1]?.length ?? 0);
  return (
    <NumberTicker
      value={value}
      decimalPlaces={decimals}
      className={`tracking-tight text-inherit dark:text-inherit ${className ?? ""}`}
      style={style}
    />
  );
}
