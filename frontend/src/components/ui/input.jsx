import { Input as InputPrimitive } from "@base-ui/react/input";
import { cn } from "@/lib/utils";

// text-base on phones stops iOS from zooming the page when the field is focused
function Input({ className, ...props }) {
  return (
    <InputPrimitive
      data-slot="input"
      className={cn(
        "h-11 w-full min-w-0 rounded-lg border border-white/15 bg-white/[0.05] px-3 text-base text-foreground outline-none transition-colors placeholder:text-muted-foreground focus-visible:border-ring focus-visible:ring-3 focus-visible:ring-ring/50 disabled:opacity-50 md:text-sm",
        className
      )}
      {...props}
    />
  );
}

export { Input };
