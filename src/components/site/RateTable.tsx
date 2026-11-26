import { ArrowDown, ArrowUp } from "lucide-react";
import { LiveIndicator } from "@/components/site/LiveIndicator";
import { RateSourcePicker } from "@/components/site/RateSourcePicker";
import { useRateSource } from "@/hooks/use-rate-source";
import { useLiveRates, type LiveRatesState } from "@/hooks/use-live-rates";
import { getRateSourceLabel } from "@/lib/rate-sources";
import { site } from "@/lib/site";
import type { RateSourceId } from "@/lib/rate-sources";
import { pickLocalized, useLocale } from "@/i18n";

type Rate = {
  code: string;
  name_fa: string;
  name_en?: string | null;
  name_ps?: string | null;
  flag: string | null;
  buy_rate: number;
  sell_rate: number;
  updated_at: string;
};

export function RateTable({
  rates,
  source,
  compact = false,
  showLiveLabel = true,
  showSourcePicker = true,
  liveNotice,
  live,
}: {
  rates: Rate[];
  source: RateSourceId;
  compact?: boolean;
  showLiveLabel?: boolean;
  showSourcePicker?: boolean;
  /** Optional line under the LIVE badge (e.g. the CMS "rates update live" notice). */
  liveNotice?: string | undefined;
  /** Live state from a parent that already polls (avoids a second poller). */
  live?: LiveRatesState | undefined;
}) {
  const { setSource } = useRateSource();
  const { locale, t, n, time } = useLocale();
  const visible = compact ? rates.slice(0, 6) : rates;
  const own = useLiveRates(source, { enabled: !live });
  const { changed, lastCheckedAt, connected } = live ?? own;
  const sourceLabel = getRateSourceLabel(source, locale);

  return (
    <div className="overflow-hidden card-elevated">
      {showSourcePicker && (
        <div className="border-b border-border bg-muted/20 px-4 py-3.5">
          <RateSourcePicker value={source} onChange={setSource} variant="inline" compact={compact} />
        </div>
      )}
      {showLiveLabel && (
        <LiveIndicator
          connected={connected}
          lastCheckedAt={lastCheckedAt}
          sourceLabel={sourceLabel}
          notice={liveNotice}
        />
      )}
      <div className="overflow-x-auto">
        <table className="w-full text-start text-sm">
          <thead className="surface-navy">
            <tr className="text-navy-foreground/80">
              <th className="px-4 py-3.5 font-semibold">{t("rates.currency")}</th>
              <th className="px-4 py-3.5 font-semibold">{t("rates.code")}</th>
              <th className="px-4 py-3.5 font-semibold">
                {t("rates.buyRate", { base: site.baseCurrency })}
              </th>
              <th className="px-4 py-3.5 font-semibold">
                {t("rates.sellRate", { base: site.baseCurrency })}
              </th>
              <th className="hidden px-4 py-3.5 font-semibold sm:table-cell">{t("rates.updated")}</th>
            </tr>
          </thead>
          <tbody>
            {visible.map((rate) => {
              const move = changed[rate.code];
              const Arrow = move === "up" ? ArrowUp : ArrowDown;
              return (
                <tr
                  key={move ? `${rate.code}-${move}-${rate.updated_at}` : rate.code}
                  className={`border-t border-border even:bg-secondary/50 ${
                    move === "up" ? "rate-flash-up" : move === "down" ? "rate-flash-down" : ""
                  }`}
                >
                  <td className="px-4 py-3.5 font-medium">
                    <span className="me-2">{rate.flag}</span>
                    {pickLocalized(rate, "name", locale)}
                  </td>
                  <td className="px-4 py-3.5 font-mono text-xs text-muted-foreground" dir="ltr">
                    {rate.code}
                  </td>
                  <td className="px-4 py-3.5 font-semibold text-success">
                    <span className="inline-flex items-center gap-1 tabular-nums">
                      {n(rate.buy_rate)}
                      {move && (
                        <Arrow
                          className={`size-3.5 ${move === "up" ? "text-success" : "text-destructive"}`}
                          aria-label={t(move === "up" ? "rates.rateUp" : "rates.rateDown")}
                        />
                      )}
                    </span>
                  </td>
                  <td className="px-4 py-3.5 font-semibold text-destructive">
                    <span className="tabular-nums">{n(rate.sell_rate)}</span>
                  </td>
                  <td className="hidden px-4 py-3.5 text-xs text-muted-foreground sm:table-cell">
                    {time(rate.updated_at)}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </div>
  );
}
