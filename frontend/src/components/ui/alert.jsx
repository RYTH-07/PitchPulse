import { cva } from "class-variance-authority";
import { cn } from "@/lib/utils";

const alertVariants = cva("flex gap-3 rounded-xl border p-3.5 text-sm [&>svg]:mt-0.5 [&>svg]:size-4 [&>svg]:shrink-0", {
  variants: {
    variant: {
      default: "border-white/10 bg-white/[0.04] text-slate-200",
      warning: "border-amber-500/30 bg-amber-500/10 text-amber-200",
      destructive: "border-red-500/30 bg-red-500/10 text-red-200",
    },
  },
  defaultVariants: { variant: "default" },
});

export function Alert({ className, variant, ...props }) {
  return <div role="alert" data-slot="alert" className={cn(alertVariants({ variant }), className)} {...props} />;
}

export function AlertTitle({ className, ...props }) {
  return <p data-slot="alert-title" className={cn("font-semibold", className)} {...props} />;
}

export function AlertDescription({ className, ...props }) {
  return <div data-slot="alert-description" className={cn("text-pretty", className)} {...props} />;
}
