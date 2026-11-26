import { useEffect, useRef, useState } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { listRates } from "@/lib/public.functions";
import type { RateSourceId } from "@/lib/rate-sources";

export type RateDirection = "up" | "down";

export const LIVE_RATES_POLL_MS = 30_000;
const FLASH_MS = 4_000;

/**
 * Polls FX rates periodically and reports which codes moved (and which way),
 * when the last successful check happened, and whether a check is in flight.
 */
export type LiveRatesState = ReturnType<typeof useLiveRates>;

/**
 * Pass `enabled: false` when a parent already polls and hands its state down,
 * so one page never runs two pollers for the same market.
 */
export function useLiveRates(
  source: RateSourceId,
  { pollMs = LIVE_RATES_POLL_MS, enabled = true }: { pollMs?: number; enabled?: boolean } = {},
) {
  const queryClient = useQueryClient();
  const [changed, setChanged] = useState<Record<string, RateDirection>>({});
  const [lastEventAt, setLastEventAt] = useState<Date | null>(null);
  const [lastCheckedAt, setLastCheckedAt] = useState<Date | null>(null);
  const [connected, setConnected] = useState(false);
  const [syncing, setSyncing] = useState(false);
  const timerRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const previousRef = useRef<Map<string, number>>(new Map());

  useEffect(() => {
    previousRef.current = new Map();
    setChanged({});
    setLastEventAt(null);
  }, [source]);

  useEffect(() => {
    if (!enabled) return;
    let cancelled = false;

    const poll = async () => {
      setSyncing(true);
      try {
        const rates = await listRates(source);
        if (cancelled) return;
        setConnected(true);
        setLastCheckedAt(new Date());
        const moved: Record<string, RateDirection> = {};
        const next = new Map<string, number>();
        for (const rate of rates) {
          const mid = Number(rate.buy_rate) + Number(rate.sell_rate);
          next.set(rate.code, mid);
          const prev = previousRef.current.get(rate.code);
          if (prev !== undefined && prev !== mid) moved[rate.code] = mid > prev ? "up" : "down";
        }
        previousRef.current = next;
        if (Object.keys(moved).length > 0) {
          void queryClient.invalidateQueries({ queryKey: ["rates", source] });
          setLastEventAt(new Date());
          setChanged((prev) => ({ ...prev, ...moved }));
          if (timerRef.current) clearTimeout(timerRef.current);
          timerRef.current = setTimeout(() => setChanged({}), FLASH_MS);
        }
      } catch {
        if (!cancelled) setConnected(false);
      } finally {
        if (!cancelled) setSyncing(false);
      }
    };

    void poll();
    const id = setInterval(() => void poll(), pollMs);
    return () => {
      cancelled = true;
      clearInterval(id);
      if (timerRef.current) clearTimeout(timerRef.current);
    };
  }, [enabled, pollMs, queryClient, source]);

  return { changed, lastEventAt, lastCheckedAt, connected, syncing, pollMs };
}
