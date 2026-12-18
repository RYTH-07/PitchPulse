import { Inbox, TriangleAlert } from "lucide-react";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";

export function LoadingState() {
  return (
    <div className="space-y-4" role="status" aria-label="Finding grounds and reading nearby stations">
      <Skeleton className="h-72" />
      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
        {[1, 2, 3].map((n) => (
          <Skeleton key={n} className="h-64" />
        ))}
      </div>
    </div>
  );
}

export function ErrorState({ message, hasData, loading, onRetry }) {
  return (
    <Alert variant="destructive">
      <TriangleAlert />
      <div className="min-w-0 space-y-3">
        <div>
          <AlertTitle>Could not load readings</AlertTitle>
          <AlertDescription className="break-words">
            {message} {hasData && "Showing the last readings that loaded."}
          </AlertDescription>
        </div>
        <Button variant="outline" onClick={onRetry} disabled={loading} className="h-11 px-5">
          Retry
        </Button>
      </div>
    </Alert>
  );
}

export function WaitingState({ message }) {
  return (
    <Alert>
      <Inbox />
      <AlertDescription>{message}</AlertDescription>
    </Alert>
  );
}

export function EmptyState({ radius, wider, onWiden }) {
  return (
    <Card className="items-start">
      <p className="text-pretty">No cricket or sports grounds are mapped within {radius} km.</p>
      {wider && (
        <Button variant="outline" onClick={() => onWiden(wider)} className="h-11 px-4">
          Widen search to {wider} km
        </Button>
      )}
    </Card>
  );
}
