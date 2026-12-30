import type { ReactNode } from "react";

/** Section heading inside a page, with an optional short explanation. */
export function SectionHeading({ title, description, actions }: { title: string; description?: ReactNode; actions?: ReactNode }) {
  return (
    <div className="flex flex-wrap items-end justify-between gap-3 pt-2">
      <div>
        <h2 className="text-base font-semibold text-ink">{title}</h2>
        {description && <p className="mt-0.5 max-w-3xl text-[13px] leading-5 text-ink-soft">{description}</p>}
      </div>
      {actions}
    </div>
  );
}
