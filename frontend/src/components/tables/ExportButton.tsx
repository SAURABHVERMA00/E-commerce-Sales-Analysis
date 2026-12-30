import { useState } from "react";

import { Download } from "lucide-react";

import { t } from "../../i18n";
import { Button } from "../ui/Button";

interface ExportButtonProps {
  label?: string;
  /** Builds and downloads the file. May fetch more rows first. */
  onExport: () => void | Promise<void>;
  disabled?: boolean;
}

export function ExportButton({ label = t("Export CSV"), onExport, disabled }: ExportButtonProps) {
  const [busy, setBusy] = useState(false);
  const [failed, setFailed] = useState(false);

  const handleClick = async () => {
    setBusy(true);
    setFailed(false);
    try {
      await onExport();
    } catch {
      setFailed(true);
    } finally {
      setBusy(false);
    }
  };

  return (
    <Button
      size="sm"
      disabled={disabled || busy}
      onClick={handleClick}
      icon={<Download className="size-3.5" aria-hidden />}
      title={failed ? t("The export failed. Try again.") : undefined}
    >
      {busy ? t("Exporting…") : failed ? t("Retry export") : label}
    </Button>
  );
}
