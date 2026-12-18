import { cn } from "@/lib/utils";

export function Skeleton({ className, ...props }) {
  return <div data-slot="skeleton" className={cn("animate-pulse rounded-xl bg-white/[0.06]", className)} {...props} />;
}
