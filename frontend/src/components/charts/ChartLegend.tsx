export interface LegendItem {
  name: string;
  color: string;
  shape?: "line" | "square";
}

/** A plain HTML legend placed above the plot, so it never overlaps the data. */
export function ChartLegend({ items }: { items: LegendItem[] }) {
  return (
    <ul className="mb-2 flex flex-wrap gap-x-4 gap-y-1">
      {items.map((item) => (
        <li key={item.name} className="flex items-center gap-1.5 text-xs text-ink-soft">
          <span
            aria-hidden
            className={item.shape === "square" ? "size-2.5 rounded-sm" : "h-0.5 w-3.5 rounded-full"}
            style={{ background: item.color }}
          />
          {item.name}
        </li>
      ))}
    </ul>
  );
}
