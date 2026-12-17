import { AlertCircle, Inbox } from "lucide-react";

export function LoadingState() {
  return (
    <div className="space-y-4" aria-label="Loading readings">
      <div className="h-48 animate-pulse rounded-2xl bg-card" />
      <div className="grid gap-4 md:grid-cols-3">
        {[1, 2, 3].map((n) => (
          <div key={n} className="h-40 animate-pulse rounded-xl bg-card" />
        ))}
      </div>
    </div>
  );
}

export function ErrorState({ message }) {
  return (
    <div role="alert" className="flex gap-3 rounded-xl border border-rose-700/50 bg-rose-950/50 p-4 text-sm text-rose-200">
      <AlertCircle className="h-4 w-4 shrink-0" />
      <p>{message}</p>
    </div>
  );
}

export function EmptyState() {
  return (
    <div className="flex flex-col items-center gap-3 rounded-xl border border-border bg-card p-10 text-center text-sm text-muted-foreground">
      <Inbox className="h-6 w-6" />
      <p>No ground readings were returned. Check the data source and refresh.</p>
    </div>
  );
}
