import { useEffect, useState } from "react";

import { Globe, Link2, Plug, RefreshCw, Store, Unplug } from "lucide-react";

import { dateLocale, t } from "../../i18n";
import { api } from "../../services/api";
import type { ActivateResponse, ConnectionStatus, ConnectorField, ConnectorInfo, InspectResponse } from "../../types/api";
import { cn } from "../../utils/cn";
import { Button } from "../ui/Button";
import { Card, CardHeader } from "../ui/Card";

const fieldClass =
  "h-9 w-full rounded-lg border border-line-strong bg-surface px-2.5 text-sm text-ink transition-colors hover:bg-canvas";
const ICONS: Record<string, typeof Store> = { shopify: Store, woocommerce: Store, url: Globe };
const AUTO_SYNC_LABELS: Record<number, string> = {
  0: t("Only when I click Sync now"),
  15: t("Every 15 minutes"),
  60: t("Every hour"),
  360: t("Every 6 hours"),
  1440: t("Once a day"),
};

function describe(error: unknown): string {
  return error instanceof Error ? error.message : t("Something went wrong.");
}

function formatDateTime(value: string | null | undefined): string {
  if (!value) return "–";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "–";
  return new Intl.DateTimeFormat(dateLocale, { day: "numeric", month: "short", year: "numeric", hour: "2-digit", minute: "2-digit" }).format(date);
}

/** Fields that only make sense for one way of signing in to a generic address. */
function isRelevant(field: ConnectorField, values: Record<string, string>): boolean {
  const auth = values.auth ?? "none";
  if (field.key === "header_name") return auth === "header";
  if (field.key === "username") return auth === "basic";
  if (field.key === "token" && "auth" in values) return auth !== "none";
  return true;
}

interface ConnectFormProps {
  disabled: boolean;
  onFetched: (response: InspectResponse) => void;
  onError: (message: string | null) => void;
}

/** Choose a store type, enter its address and key, and fetch its orders. */
export function ConnectForm({ disabled, onFetched, onError }: ConnectFormProps) {
  const [connectors, setConnectors] = useState<ConnectorInfo[] | null>(null);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [selected, setSelected] = useState<string | null>(null);
  const [values, setValues] = useState<Record<string, Record<string, string>>>({});
  const [fetching, setFetching] = useState(false);

  useEffect(() => {
    let cancelled = false;
    api
      .connectors()
      .then((list) => {
        if (cancelled) return;
        setConnectors(list);
        setValues(
          Object.fromEntries(list.map((item) => [item.key, Object.fromEntries(item.fields.map((field) => [field.key, field.default]))])),
        );
      })
      .catch((problem: unknown) => !cancelled && setLoadError(describe(problem)));
    return () => {
      cancelled = true;
    };
  }, []);

  const connector = connectors?.find((item) => item.key === selected) ?? null;
  const current = connector ? (values[connector.key] ?? {}) : {};
  const visible = connector?.fields.filter((field) => isRelevant(field, current)) ?? [];
  const ready = visible.every((field) => !field.required || (current[field.key] ?? "").trim() !== "");

  const setValue = (key: string, value: string) => {
    if (!connector) return;
    setValues({ ...values, [connector.key]: { ...current, [key]: value } });
  };

  const fetchOrders = async () => {
    if (!connector) return;
    onError(null);
    setFetching(true);
    try {
      // Only what is on screen is sent, so a key typed for another sign-in method does not travel.
      const config = Object.fromEntries(visible.map((field) => [field.key, current[field.key] ?? ""]));
      onFetched(await api.fetchFromStore(connector.key, config));
      // The server has the key now; do not keep a copy in the page.
      const secrets = connector.fields.filter((field) => field.kind === "secret").map((field) => [field.key, ""]);
      setValues((all) => ({ ...all, [connector.key]: { ...all[connector.key], ...Object.fromEntries(secrets) } }));
    } catch (problem) {
      onError(describe(problem));
    } finally {
      setFetching(false);
    }
  };

  return (
    <Card>
      <CardHeader
        title={t("Connect a store or website")}
        subtitle={t("Fetch orders straight from the store instead of exporting a file. You confirm the columns once; after that one click (or a timer) brings in new orders.")}
      />
      <div className="px-5 pb-5 pt-4">
        {loadError && <p className="text-sm text-negative">{loadError}</p>}
        {!connectors && !loadError && <p className="text-sm text-ink-soft">{t("Loading…")}</p>}
        {connectors && (
          <div className="grid grid-cols-1 gap-3 md:grid-cols-3" role="radiogroup" aria-label={t("Where the orders come from")}>
            {connectors.map((item) => {
              const Icon = ICONS[item.key] ?? Link2;
              const active = item.key === selected;
              return (
                <button
                  key={item.key}
                  type="button"
                  role="radio"
                  aria-checked={active}
                  disabled={disabled || fetching}
                  onClick={() => setSelected(item.key)}
                  className={cn(
                    "flex items-start gap-3 rounded-xl border px-4 py-3 text-left transition-colors",
                    active ? "border-brand-500 bg-brand-50" : "border-line-strong hover:bg-canvas",
                  )}
                >
                  <Icon className={cn("mt-0.5 size-5 shrink-0", active ? "text-brand-700" : "text-ink-soft")} aria-hidden />
                  <span>
                    <span className="block text-sm font-semibold text-ink">{t(item.name)}</span>
                    <span className="mt-0.5 block text-[13px] leading-5 text-ink-soft">{t(item.description)}</span>
                  </span>
                </button>
              );
            })}
          </div>
        )}

        {connector && (
          <form
            className="mt-5"
            onSubmit={(event) => {
              event.preventDefault();
              void fetchOrders();
            }}
          >
            <div className="grid grid-cols-1 gap-x-6 gap-y-4 md:grid-cols-2">
              {visible.map((field) => (
                <label key={field.key} className="block text-[13px] text-ink-soft">
                  {t(field.label)}
                  {field.required && <span className="ml-1.5 text-xs font-medium text-negative">{t("Required")}</span>}
                  {field.kind === "select" ? (
                    <select className={cn(fieldClass, "mt-1")} value={current[field.key] ?? field.default} onChange={(event) => setValue(field.key, event.target.value)}>
                      {field.options.map((option) => (
                        <option key={option.value} value={option.value}>
                          {t(option.label)}
                        </option>
                      ))}
                    </select>
                  ) : (
                    <input
                      className={cn(fieldClass, "mt-1")}
                      type={field.kind === "secret" ? "password" : field.kind === "date" ? "date" : "text"}
                      autoComplete={field.kind === "secret" ? "new-password" : "off"}
                      spellCheck={false}
                      maxLength={2000}
                      placeholder={field.placeholder}
                      value={current[field.key] ?? ""}
                      onChange={(event) => setValue(field.key, event.target.value)}
                    />
                  )}
                  {field.help && <span className="mt-1 block text-xs leading-4 text-ink-faint">{t(field.help)}</span>}
                </label>
              ))}
            </div>
            <div className="mt-5 flex flex-wrap items-center gap-3">
              <Button type="submit" variant="primary" disabled={!ready || disabled || fetching} icon={<Plug className="size-4" aria-hidden />}>
                {fetching ? t("Fetching orders…") : t("Fetch orders")}
              </Button>
              <span className="max-w-xl text-xs leading-4 text-ink-faint">
                {t(
                  "Use a read-only key. It is sent to this app’s server and kept there so it can sync later; it is never shown again and you can delete it at any time with Disconnect.",
                )}
              </span>
            </div>
          </form>
        )}
      </div>
    </Card>
  );
}

interface ConnectionCardProps {
  status: ConnectionStatus;
  disabled: boolean;
  onChanged: (status: ConnectionStatus) => void;
  onSynced: (response: ActivateResponse) => void;
  onError: (message: string | null) => void;
}

/** The connected store: when it was last read, a button to read it again, and how often to do so automatically. */
export function ConnectionCard({ status, disabled, onChanged, onSynced, onError }: ConnectionCardProps) {
  const [syncing, setSyncing] = useState(false);
  const [confirming, setConfirming] = useState(false);
  const busy = syncing || status.syncing;

  const sync = async () => {
    onError(null);
    setSyncing(true);
    try {
      onSynced(await api.syncConnection());
    } catch (problem) {
      onError(describe(problem));
    } finally {
      setSyncing(false);
      api.connection().then(onChanged).catch(() => undefined);
    }
  };

  const setAutoSync = async (minutes: number) => {
    onError(null);
    try {
      onChanged(await api.setAutoSync(minutes));
    } catch (problem) {
      onError(describe(problem));
    }
  };

  const disconnect = async () => {
    setConfirming(false);
    try {
      onChanged(await api.disconnectStore());
    } catch (problem) {
      onError(describe(problem));
    }
  };

  return (
    <Card>
      <CardHeader
        title={t("Connected to {name}", { name: t(status.connector_name ?? "") })}
        subtitle={status.source ?? undefined}
        actions={
          confirming ? (
            <>
              <span className="text-[13px] text-ink-soft">{t("Delete the saved key? The data stays.")}</span>
              <Button size="sm" variant="primary" onClick={() => void disconnect()}>
                {t("Yes, disconnect")}
              </Button>
              <Button size="sm" onClick={() => setConfirming(false)}>
                {t("Keep")}
              </Button>
            </>
          ) : (
            <>
              <Button size="sm" variant="primary" disabled={busy || disabled} onClick={() => void sync()} icon={<RefreshCw className={cn("size-3.5", busy && "animate-spin")} aria-hidden />}>
                {busy ? t("Syncing…") : t("Sync now")}
              </Button>
              <Button size="sm" disabled={busy} onClick={() => setConfirming(true)} icon={<Unplug className="size-3.5" aria-hidden />}>
                {t("Disconnect")}
              </Button>
            </>
          )
        }
      />
      <div className="grid grid-cols-1 gap-x-6 gap-y-4 px-5 pb-5 pt-4 text-sm md:grid-cols-3">
        <div>
          <p className="text-[13px] text-ink-soft">{t("Last successful sync")}</p>
          <p className="font-medium text-ink">{formatDateTime(status.last_sync_at)}</p>
        </div>
        <div>
          <p className="text-[13px] text-ink-soft">{t("Last attempt")}</p>
          <p className={cn("font-medium", status.last_sync_status === "failed" ? "text-negative" : "text-ink")}>
            {status.last_sync_status === "failed" ? t("Failed") : t("Succeeded")}
          </p>
        </div>
        <label className="block text-[13px] text-ink-soft">
          {t("Sync automatically")}
          <select
            className={cn(fieldClass, "mt-1")}
            value={status.auto_sync_minutes}
            disabled={busy}
            onChange={(event) => void setAutoSync(Number(event.target.value))}
          >
            {status.auto_sync_choices.map((minutes) => (
              <option key={minutes} value={minutes}>
                {AUTO_SYNC_LABELS[minutes] ?? t("Every {minutes} minutes", { minutes })}
              </option>
            ))}
          </select>
        </label>
        {status.last_sync_status === "failed" && status.last_error && (
          <p className="text-[13px] leading-5 text-ink-soft md:col-span-3" role="status">
            <span className="font-medium text-negative">{t("The last sync failed.")}</span> {status.last_error}{" "}
            {t("The dashboard still shows the data from the last successful sync.")}
          </p>
        )}
      </div>
    </Card>
  );
}
