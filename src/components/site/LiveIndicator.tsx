import { useLocale } from "@/i18n";
import { cn } from "@/lib/utils";

type LiveStatus = "live" | "connecting" | "offline";

function liveStatus(connected: boolean, lastCheckedAt: Date | null): LiveStatus {
  if (!connected && !lastCheckedAt) return "connecting";
  return connected ? "live" : "offline";
}

/** Pulsing beacon dot: green (live), amber (connecting), grey (offline). */
export function LiveBeacon({ status, className }: { status: LiveStatus; className?: string | undefined }) {
  const color =
    status === "live" ? "bg-success" : status === "connecting" ? "bg-warning" : "bg-muted-foreground/50";
  return (
    <span className={cn("relative inline-flex size-2.5 shrink-0", className)} aria-hidden="true">
      {status !== "offline" && (
        <span className={cn("absolute inline-flex size-full rounded-full opacity-70 motion-safe:animate-ping", color)} />
      )}
      <span className={cn("relative inline-flex size-2.5 rounded-full", color)} />
    </span>
  );
}

function StatusPill({ status, small = false }: { status: LiveStatus; small?: boolean }) {
  const { t } = useLocale();
  return (
    <span
      className={cn(
        "inline-flex shrink-0 items-center rounded-full border font-bold uppercase tracking-wider",
        small ? "gap-1.5 px-2 py-0.5" : "gap-2 px-2.5 py-1 text-[11px]",
        status === "live" && "border-success/40 bg-success/15 text-success",
        status === "connecting" && "border-warning/40 bg-warning/15 text-warning-foreground dark:text-warning",
        status === "offline" && "border-border bg-muted text-muted-foreground",
      )}
    >
      <LiveBeacon status={status} className={small ? "size-2 [&>span]:size-2" : undefined} />
      {status === "offline" ? t("rates.offline") : t("rates.live")}
    </span>
  );
}

/** Header strip for live rate tables: LIVE badge with beacon and market name. */
export function LiveIndicator({
  connected,
  lastCheckedAt,
  sourceLabel,
  notice,
  className,
}: {
  connected: boolean;
  lastCheckedAt: Date | null;
  sourceLabel: string;
  notice?: string | undefined;
  className?: string | undefined;
}) {
  const { t } = useLocale();
  const status = liveStatus(connected, lastCheckedAt);

  return (
    <div
      className={cn("border-b border-border bg-success/[0.06] px-4 py-3", className)}
      role="status"
      aria-live="polite"
    >
      <div className="flex flex-wrap items-center justify-between gap-x-4 gap-y-2">
        <div className="flex min-w-0 items-center gap-3">
          <StatusPill status={status} />
          <div className="min-w-0 text-sm">
            <p className="truncate font-semibold">{t("rates.liveRates", { source: sourceLabel })}</p>
            {notice ? <p className="truncate text-xs text-muted-foreground">{notice}</p> : null}
          </div>
        </div>
        {status !== "live" && <span className="text-xs text-muted-foreground">{t("rates.connecting")}</span>}
      </div>
    </div>
  );
}

/** Compact one-line variant for small cards (e.g. the home hero calculator). */
export function LiveBadge({
  connected,
  lastCheckedAt,
  className,
}: {
  connected: boolean;
  lastCheckedAt: Date | null;
  className?: string | undefined;
}) {
  const { t } = useLocale();
  const status = liveStatus(connected, lastCheckedAt);
  return (
    <div
      className={cn("flex items-center justify-between gap-3 text-[11px]", className)}
      role="status"
      aria-live="polite"
    >
      <StatusPill status={status} small />
      {status !== "live" && <span className="truncate text-muted-foreground">{t("rates.connecting")}</span>}
    </div>
  );
}
