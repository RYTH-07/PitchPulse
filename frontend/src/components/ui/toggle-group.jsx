import { Toggle } from "@base-ui/react/toggle";
import { ToggleGroup as ToggleGroupPrimitive } from "@base-ui/react/toggle-group";
import { cn } from "@/lib/utils";

function ToggleGroup({ className, ...props }) {
  return (
    <ToggleGroupPrimitive
      data-slot="toggle-group"
      className={cn("inline-flex h-11 overflow-hidden rounded-lg ring-1 ring-inset ring-white/15", className)}
      {...props}
    />
  );
}

function ToggleGroupItem({ className, ...props }) {
  return (
    <Toggle
      data-slot="toggle-group-item"
      className={cn(
        "inline-flex h-11 min-w-14 items-center justify-center px-3 text-sm font-medium text-muted-foreground outline-none transition-colors hover:text-foreground focus-visible:ring-3 focus-visible:ring-inset focus-visible:ring-ring/50 data-[pressed]:bg-primary data-[pressed]:text-primary-foreground",
        className
      )}
      {...props}
    />
  );
}

export { ToggleGroup, ToggleGroupItem };
