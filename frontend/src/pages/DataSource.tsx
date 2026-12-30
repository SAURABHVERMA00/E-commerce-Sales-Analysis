import { useEffect, useRef, useState, type ChangeEvent, type DragEvent } from "react";

import { CheckCircle2, FileSpreadsheet, RotateCcw, TriangleAlert, Upload } from "lucide-react";
import { Link } from "react-router-dom";

import { ConnectForm, ConnectionCard } from "../components/data/StoreConnection";
import { SectionHeading } from "../components/dashboard/PageHeader";
import { Button } from "../components/ui/Button";
import { Card, CardHeader } from "../components/ui/Card";
import { useFilters } from "../hooks/FiltersContext";
import { t } from "../i18n";
import { api } from "../services/api";
import type { ActivateResponse, ConnectionStatus, DatasetProfile, InspectResponse, StatusValue } from "../types/api";
import { cn } from "../utils/cn";
import { formatDate, formatNumber, formatPercent } from "../utils/format";

const ACCEPTED = ".csv,.tsv,.txt,.xlsx";
const REQUIRED_NOTE: Record<string, string> = {
  order_date: t("Required"),
  amount: t("Required, unless a unit price is chosen"),
};
/** Roles whose display name the user can change, e.g. "State" or "Country" for the region. */
const NAMED_ROLES = ["region", "channel", "variant"] as const;
const OPTIONAL_ROLES = ["product", "category", "variant", "region", "city", "channel", "status", "customer_type"] as const;
const ROLE_NAMES: Record<string, string> = {
  product: t("Products"), category: t("Categories"), variant: t("Variants"), region: t("Regions"), city: t("Cities"),
  channel: t("Channels"), status: t("Order status"), customer_type: t("Customer types"),
};
const NAMED_ROLE_PROMPTS: Record<(typeof NAMED_ROLES)[number], string> = {
  region: t("Name shown for the region"),
  channel: t("Name shown for the channel"),
  variant: t("Name shown for the variant"),
};
const RECORD_LABELS: Record<string, string> = {
  sale: t("Sales"),
  returned: t("Returned orders"),
  refund: t("Refunds (negative rows)"),
  cancelled: t("Cancelled orders"),
  no_value: t("No quantity or amount (excluded)"),
  invalid_date: t("Unreadable date (excluded)"),
  "exact_duplicate (removed)": t("Exact duplicates (removed)"),
};

const fieldClass =
  "h-9 w-full rounded-lg border border-line-strong bg-surface px-2.5 text-sm text-ink transition-colors hover:bg-canvas";

function describe(error: unknown): string {
  return error instanceof Error ? error.message : t("Something went wrong.");
}

/** Today's date written in a strptime format, so the options read as examples rather than codes. */
function dateExample(format: string): string {
  const parts: Record<string, string> = {
    "%Y": "2024", "%y": "24", "%m": "03", "%d": "25", "%b": "Mar", "%H": "14", "%M": "30", "%S": "00",
  };
  return format.replace(/%[YymdbHMS]/g, (code) => parts[code] ?? code);
}

export function DataSource() {
  const { meta, resetFilters, reloadData } = useFilters();
  const fileInput = useRef<HTMLInputElement>(null);

  const [dragging, setDragging] = useState(false);
  const [uploading, setUploading] = useState<string | null>(null);
  const [progress, setProgress] = useState(0);
  const [error, setError] = useState<string | null>(null);

  const [inspected, setInspected] = useState<InspectResponse | null>(null);
  const [profile, setProfile] = useState<DatasetProfile | null>(null);
  const [statuses, setStatuses] = useState<StatusValue[]>([]);
  const [applying, setApplying] = useState(false);
  const [result, setResult] = useState<ActivateResponse | null>(null);
  const [confirmSample, setConfirmSample] = useState(false);
  const [connection, setConnection] = useState<ConnectionStatus | null>(null);

  const loadConnection = () => {
    api.connection().then(setConnection).catch(() => undefined);
  };
  useEffect(loadConnection, []);

  /** A file and a store fetch both end here: the same mapping screen follows. */
  const review = (response: InspectResponse) => {
    setResult(null);
    setInspected(response);
    setProfile(response.suggestion);
    setStatuses(response.status_values);
  };

  const dataset = meta?.dataset;

  const upload = async (file: File) => {
    setError(null);
    setResult(null);
    setInspected(null);
    setProfile(null);
    setProgress(0);
    setUploading(file.name);
    try {
      review(await api.inspectDataset(file, setProgress));
    } catch (problem) {
      setError(describe(problem));
    } finally {
      setUploading(null);
    }
  };

  const onPick = (event: ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    event.target.value = "";
    if (file) void upload(file);
  };

  const onDrop = (event: DragEvent<HTMLDivElement>) => {
    event.preventDefault();
    setDragging(false);
    const file = event.dataTransfer.files?.[0];
    if (file) void upload(file);
  };

  const setColumn = async (role: string, column: string) => {
    if (!profile || !inspected) return;
    const columns = { ...profile.columns };
    if (column) columns[role] = column;
    else delete columns[role];
    let next: DatasetProfile = { ...profile, columns };
    if (role === "status") {
      // A different status column has different values to group.
      let values: StatusValue[] = [];
      if (column) {
        try {
          values = (await api.statusValues(inspected.upload_id, column)).status_values;
        } catch (problem) {
          setError(describe(problem));
        }
      }
      setStatuses(values);
      next = { ...next, status_groups: Object.fromEntries(values.map((item) => [item.value, item.group])) };
    }
    setProfile(next);
  };

  const finish = (response: ActivateResponse) => {
    setResult(response);
    setInspected(null);
    setProfile(null);
    // Filters chosen for the previous dataset rarely make sense for the new one.
    resetFilters();
    reloadData();
    // Uploading a file or going back to the sample drops a store connection; connecting creates one.
    loadConnection();
  };

  const apply = async () => {
    if (!profile || !inspected) return;
    setError(null);
    setApplying(true);
    try {
      finish(await api.activateDataset(inspected.upload_id, profile));
    } catch (problem) {
      setError(describe(problem));
    } finally {
      setApplying(false);
    }
  };

  const useSample = async () => {
    setError(null);
    setConfirmSample(false);
    setApplying(true);
    try {
      finish(await api.useSampleDataset());
    } catch (problem) {
      setError(describe(problem));
    } finally {
      setApplying(false);
    }
  };

  const taken = new Set(Object.values(profile?.columns ?? {}));
  const columnByName = new Map(inspected?.columns.map((column) => [column.name, column]));
  const canApply = Boolean(profile?.columns.order_date && (profile.columns.amount || profile.columns.unit_price));

  return (
    <>
      <Card>
        <CardHeader
          title={t("Current dataset")}
          subtitle={t("Everything in the dashboard is calculated from this data")}
          actions={
            confirmSample ? (
              <>
                <span className="text-[13px] text-ink-soft">{t("Replace the current data with the sample?")}</span>
                <Button size="sm" variant="primary" onClick={() => void useSample()}>
                  {t("Yes, use the sample")}
                </Button>
                <Button size="sm" onClick={() => setConfirmSample(false)}>
                  {t("Keep current")}
                </Button>
              </>
            ) : (
              <Button size="sm" disabled={applying} onClick={() => setConfirmSample(true)} icon={<RotateCcw className="size-3.5" aria-hidden />}>
                {t("Use the sample dataset")}
              </Button>
            )
          }
        />
        {dataset && meta ? (
          <div className="px-5 pb-5 pt-4">
            <dl className="grid grid-cols-2 gap-x-6 gap-y-4 text-sm md:grid-cols-4">
              <div>
                <dt className="text-[13px] text-ink-soft">{t("Name")}</dt>
                <dd className="font-medium text-ink">{dataset.name}</dd>
              </div>
              <div>
                <dt className="text-[13px] text-ink-soft">{t("Source")}</dt>
                <dd className="break-all font-medium text-ink">{dataset.source_file || "–"}</dd>
              </div>
              <div>
                <dt className="text-[13px] text-ink-soft">{t("Period")}</dt>
                <dd className="font-medium text-ink">
                  {formatDate(meta.min_date)} – {formatDate(meta.max_date)}
                </dd>
              </div>
              <div>
                <dt className="text-[13px] text-ink-soft">{t("Rows read · currency")}</dt>
                <dd className="font-medium text-ink">
                  {formatNumber(dataset.raw_rows)} · {dataset.currency}
                </dd>
              </div>
            </dl>
            <p className="mt-5 text-[13px] text-ink-soft">{t("What this data supports")}</p>
            <ul className="mt-2 flex flex-wrap gap-2">
              {OPTIONAL_ROLES.map((role) => {
                const available = dataset.capabilities[role];
                return (
                  <li
                    key={role}
                    className={cn(
                      "rounded-full border px-2.5 py-1 text-xs font-medium",
                      available ? "border-brand-100 bg-brand-50 text-brand-700" : "border-line bg-canvas text-ink-faint",
                    )}
                    title={available ? t("Column: {column}", { column: dataset.columns[role] ?? "" }) : t("No column chosen; related charts are hidden")}
                  >
                    {available ? ROLE_NAMES[role] : t("{name} · not in the data", { name: ROLE_NAMES[role] })}
                  </li>
                );
              })}
            </ul>
          </div>
        ) : (
          <p className="px-5 pb-5 pt-4 text-sm text-ink-soft">{t("Loading…")}</p>
        )}
      </Card>

      {connection?.connected && (
        <ConnectionCard status={connection} disabled={applying} onChanged={setConnection} onSynced={finish} onError={setError} />
      )}

      {result && (
        <Card className="border-brand-100">
          <div className="flex flex-wrap items-start gap-3 px-5 py-5">
            <CheckCircle2 className="mt-0.5 size-5 shrink-0 text-positive" aria-hidden />
            <div className="min-w-0 flex-1">
              <p className="text-sm font-semibold text-ink">{t("The dashboard now shows “{name}”", { name: result.dataset.name })}</p>
              <p className="mt-0.5 text-[13px] text-ink-soft">{t("Every row was classified as follows.")}</p>
              <table className="mt-3 w-full max-w-xl text-[13px]">
                <tbody>
                  {result.data_quality.map((row) => (
                    <tr key={row.record_type} className="border-t border-line">
                      <td className="py-1.5 text-ink">{RECORD_LABELS[row.record_type] ?? row.record_type}</td>
                      <td className="tabular py-1.5 text-right font-medium text-ink">{formatNumber(row.rows)}</td>
                      <td className="tabular w-20 py-1.5 text-right text-ink-soft">{formatPercent(row.pct_of_raw_rows)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
              <Link to="/" className="mt-4 inline-block text-sm font-medium text-brand-700 hover:underline">
                {t("Open the overview")}
              </Link>
            </div>
          </div>
        </Card>
      )}

      <SectionHeading
        title={t("Use your own data")}
        description={t("Upload a file of orders or connect a store. No code changes are needed; you only confirm what each column means.")}
      />

      <Card>
        <div
          className={cn(
            "m-5 flex flex-col items-center justify-center rounded-xl border-2 border-dashed px-6 py-10 text-center transition-colors",
            dragging ? "border-brand-500 bg-brand-50" : "border-line-strong",
          )}
          onDragOver={(event) => {
            event.preventDefault();
            setDragging(true);
          }}
          onDragLeave={() => setDragging(false)}
          onDrop={onDrop}
        >
          <span className="flex size-10 items-center justify-center rounded-full bg-canvas text-ink-soft">
            <Upload className="size-5" aria-hidden />
          </span>
          {uploading ? (
            <div className="mt-3 w-full max-w-sm" role="status">
              <p className="text-sm font-medium text-ink">
                {progress < 1
                  ? t("Uploading {file}…", { file: uploading })
                  : t("Reading {file}… large Excel files can take a minute", { file: uploading })}
              </p>
              <div className="mt-3 h-1.5 overflow-hidden rounded-full bg-canvas">
                <div className="h-full rounded-full bg-brand-600 transition-all" style={{ width: `${Math.round(progress * 100)}%` }} />
              </div>
            </div>
          ) : (
            <>
              <p className="mt-3 text-sm font-medium text-ink">{t("Drop a CSV or Excel file here")}</p>
              <p className="mt-1 max-w-md text-[13px] leading-5 text-ink-soft">
                {t(
                  "It needs a date column and an amount (or a unit price). Order ID, product, category, region, status and the rest are optional; charts that depend on a missing column are hidden.",
                )}
              </p>
              <Button className="mt-4" variant="primary" disabled={applying} onClick={() => fileInput.current?.click()} icon={<FileSpreadsheet className="size-4" aria-hidden />}>
                {t("Choose a file")}
              </Button>
            </>
          )}
          <input ref={fileInput} type="file" accept={ACCEPTED} className="sr-only" onChange={onPick} aria-label={t("Sales file to upload")} />
        </div>
      </Card>

      <ConnectForm disabled={applying || uploading !== null} onFetched={review} onError={setError} />

      {error && (
        <div className="flex items-start gap-3 rounded-xl border border-negative/30 bg-surface px-5 py-4" role="alert">
          <TriangleAlert className="mt-0.5 size-5 shrink-0 text-negative" aria-hidden />
          <div>
            <p className="text-sm font-semibold text-ink">{t("This did not work")}</p>
            <p className="mt-0.5 text-[13px] leading-5 text-ink-soft">{error}</p>
            <p className="mt-1 text-[13px] text-ink-faint">{t("The dashboard still shows the data it had before.")}</p>
          </div>
        </div>
      )}

      {inspected && profile && (
        <>
          <Card>
            <CardHeader
              title={t("What does each column mean?")}
              subtitle={t(
                "{file} · {rows} rows · {columns} columns. The choices below were guessed from the column names; correct any that are wrong.",
                { file: inspected.filename, rows: formatNumber(inspected.rows), columns: inspected.columns.length },
              )}
            />
            {inspected.notes.length > 0 && (
              <ul className="mx-5 mt-4 list-disc space-y-1 rounded-lg bg-canvas py-3 pl-8 pr-4 text-[13px] leading-5 text-ink-soft">
                {inspected.notes.map((note) => (
                  <li key={note}>{t(note)}</li>
                ))}
              </ul>
            )}
            <div className="mt-4 overflow-x-auto">
              <table className="w-full min-w-[720px] text-sm">
                <thead>
                  <tr className="border-y border-line bg-canvas text-left text-xs font-medium text-ink-soft">
                    <th className="px-5 py-2.5 font-medium">{t("The dashboard needs")}</th>
                    <th className="px-3 py-2.5 font-medium">{t("Column in your data")}</th>
                    <th className="px-5 py-2.5 font-medium">{t("Example values")}</th>
                  </tr>
                </thead>
                <tbody>
                  {inspected.roles.map((role) => {
                    const chosen = profile.columns[role.key] ?? "";
                    const samples = columnByName.get(chosen)?.samples ?? [];
                    return (
                      <tr key={role.key} className="border-b border-line align-top last:border-b-0">
                        <td className="px-5 py-3">
                          <label htmlFor={`role-${role.key}`} className="font-medium text-ink">
                            {t(role.label)}
                          </label>
                          {REQUIRED_NOTE[role.key] && <span className="ml-2 text-xs font-medium text-negative">{REQUIRED_NOTE[role.key]}</span>}
                          <p className="mt-0.5 max-w-sm text-[13px] leading-5 text-ink-soft">{t(role.description)}</p>
                        </td>
                        <td className="w-64 px-3 py-3">
                          <select
                            id={`role-${role.key}`}
                            className={fieldClass}
                            value={chosen}
                            onChange={(event) => void setColumn(role.key, event.target.value)}
                          >
                            <option value="">{t("Not in this data")}</option>
                            {inspected.columns.map((column) => (
                              <option key={column.name} value={column.name} disabled={column.name !== chosen && taken.has(column.name)}>
                                {column.name}
                              </option>
                            ))}
                          </select>
                        </td>
                        <td className="px-5 py-3 text-[13px] leading-5 text-ink-soft">{samples.length ? samples.join(" · ") : "–"}</td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </Card>

          <Card>
            <CardHeader title={t("Details")} subtitle={t("How to read the dates and the money, and what to call things")} />
            <div className="grid grid-cols-1 gap-x-6 gap-y-4 px-5 pb-5 pt-4 md:grid-cols-2 xl:grid-cols-3">
              <label className="block text-[13px] text-ink-soft">
                {t("Dataset name")}
                <input
                  className={cn(fieldClass, "mt-1")}
                  value={profile.name}
                  maxLength={120}
                  onChange={(event) => setProfile({ ...profile, name: event.target.value })}
                />
              </label>
              <label className="block text-[13px] text-ink-soft">
                {t("Currency")}
                <select className={cn(fieldClass, "mt-1")} value={profile.currency} onChange={(event) => setProfile({ ...profile, currency: event.target.value })}>
                  {inspected.currency_options.map((code) => (
                    <option key={code} value={code}>
                      {code}
                    </option>
                  ))}
                </select>
              </label>
              <label className="block text-[13px] text-ink-soft">
                {t("Date format")}
                <select
                  className={cn(fieldClass, "mt-1")}
                  value={profile.date_format ?? ""}
                  onChange={(event) => setProfile({ ...profile, date_format: event.target.value || null })}
                >
                  <option value="">{t("Detect automatically")}</option>
                  {inspected.date_format_options.map((format) => (
                    <option key={format} value={format}>
                      {dateExample(format)}
                    </option>
                  ))}
                </select>
                <span className="mt-1 block text-xs text-ink-faint">{t("Each option shows 25 March 2024 written in that format.")}</span>
              </label>
              {NAMED_ROLES.filter((role) => profile.columns[role]).map((role) => (
                <label key={role} className="block text-[13px] text-ink-soft">
                  {NAMED_ROLE_PROMPTS[role]}
                  <input
                    className={cn(fieldClass, "mt-1")}
                    value={profile.labels[role] ?? ""}
                    maxLength={30}
                    onChange={(event) => setProfile({ ...profile, labels: { ...profile.labels, [role]: event.target.value } })}
                  />
                </label>
              ))}
              <label className="flex items-center gap-2 self-end pb-2 text-sm text-ink">
                <input
                  type="checkbox"
                  className="size-4 accent-brand-600"
                  checked={profile.remove_duplicates}
                  onChange={(event) => setProfile({ ...profile, remove_duplicates: event.target.checked })}
                />
                {t("Remove rows that are exact copies of another row")}
              </label>
            </div>
          </Card>

          {profile.columns.status && statuses.length > 0 && (
            <Card>
              <CardHeader
                title={t("What does each order status mean?")}
                subtitle={t("Cancelled orders are counted separately and returned orders are subtracted from revenue, so these two groups matter most")}
              />
              <div className="mt-4 overflow-x-auto">
                <table className="w-full min-w-[520px] text-sm">
                  <thead>
                    <tr className="border-y border-line bg-canvas text-left text-xs font-medium text-ink-soft">
                      <th className="px-5 py-2.5 font-medium">{t("Status in your data")}</th>
                      <th className="px-3 py-2.5 text-right font-medium">{t("Rows")}</th>
                      <th className="px-5 py-2.5 font-medium">{t("Counts as")}</th>
                    </tr>
                  </thead>
                  <tbody>
                    {statuses.map((status) => (
                      <tr key={status.value} className="border-b border-line last:border-b-0">
                        <td className="px-5 py-2 font-medium text-ink">{status.value}</td>
                        <td className="tabular px-3 py-2 text-right text-ink-soft">{formatNumber(status.rows)}</td>
                        <td className="w-56 px-5 py-2">
                          <select
                            aria-label={t("Group for status {status}", { status: status.value })}
                            className={cn(fieldClass, "h-8 text-[13px]")}
                            value={profile.status_groups[status.value] ?? "Other"}
                            onChange={(event) =>
                              setProfile({ ...profile, status_groups: { ...profile.status_groups, [status.value]: event.target.value } })
                            }
                          >
                            {inspected.status_group_options
                              .filter((group) => group !== "Not recorded")
                              .map((group) => (
                                <option key={group} value={group}>
                                  {t(group)}
                                </option>
                              ))}
                          </select>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </Card>
          )}

          <div className="flex flex-wrap items-center gap-3">
            <Button variant="primary" disabled={!canApply || applying} onClick={() => void apply()}>
              {applying ? t("Preparing the data…") : t("Use this data in the dashboard")}
            </Button>
            <Button
              disabled={applying}
              onClick={() => {
                setInspected(null);
                setProfile(null);
                setError(null);
              }}
            >
              {t("Cancel")}
            </Button>
            {!canApply && <span className="text-[13px] text-ink-soft">{t("Choose the order date and an amount or unit price first.")}</span>}
          </div>
        </>
      )}
    </>
  );
}
