import { cn } from "@/lib/utils";

function Card({ className, ...props }) {
  return (
    <div
      data-slot="card"
      className={cn("flex flex-col gap-4 rounded-2xl border border-white/10 bg-white/[0.04] p-4 text-card-foreground backdrop-blur-md sm:p-5", className)}
      {...props}
    />
  );
}

function CardTitle({ className, ...props }) {
  return <h2 data-slot="card-title" className={cn("text-lg font-semibold leading-snug", className)} {...props} />;
}

function CardDescription({ className, ...props }) {
  return <p data-slot="card-description" className={cn("text-pretty text-sm text-muted-foreground", className)} {...props} />;
}

// Footer is a divider and spacing, not another box
function CardFooter({ className, ...props }) {
  return <div data-slot="card-footer" className={cn("mt-auto border-t border-white/10 pt-3", className)} {...props} />;
}

export { Card, CardTitle, CardDescription, CardFooter };
