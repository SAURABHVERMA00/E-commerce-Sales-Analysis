import type { ReactNode, SelectHTMLAttributes } from "react";

import { ChevronDown } from "lucide-react";

import { cn } from "../../utils/cn";

interface SelectProps extends Omit<SelectHTMLAttributes<HTMLSelectElement>, "size"> {
  label: string;
  /** Hide the label visually but keep it for screen readers. */
  hideLabel?: boolean;
  icon?: ReactNode;
  size?: "sm" | "md";
}

export function Select({ label, hideLabel = true, icon, size = "md", className, children, ...props }: SelectProps) {
  return (
    <label className={cn("relative inline-flex items-center", className)}>
      <span className={hideLabel ? "sr-only" : "mr-2 text-[13px] text-ink-soft"}>{label}</span>
      {icon && <span className="pointer-events-none absolute left-2.5 text-ink-faint">{icon}</span>}
      <select
        className={cn(
          "w-full appearance-none rounded-lg border border-line-strong bg-surface pr-8 font-medium text-ink",
          "transition-colors hover:bg-canvas",
          size === "md" ? "h-9 text-sm" : "h-8 text-[13px]",
          icon ? "pl-8" : "pl-3",
        )}
        {...props}
      >
        {children}
      </select>
      <ChevronDown className="pointer-events-none absolute right-2.5 size-4 text-ink-faint" aria-hidden />
    </label>
  );
}
