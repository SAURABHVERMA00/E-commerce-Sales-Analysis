import { t } from "../../i18n";
import { Boxes, Database, LayoutDashboard, LifeBuoy, Lightbulb, PackageCheck, TrendingUp, type LucideIcon } from "lucide-react";

export interface NavItem {
  path: string;
  label: string;
  title: string;
  description: string;
  icon: LucideIcon;
}

export const NAV_ITEMS: NavItem[] = [
  { path: "/", label: t("Overview"), title: t("Overview"), description: t("Executive summary of sales performance"), icon: LayoutDashboard },
  { path: "/products", label: t("Product Analytics"), title: t("Product Analytics"), description: t("What sells, what earns and how concentrated revenue is"), icon: Boxes },
  { path: "/sales", label: t("Sales Analytics"), title: t("Sales Analytics"), description: t("Revenue and orders over time and by region"), icon: TrendingUp },
  { path: "/fulfilment", label: t("Orders & Fulfilment"), title: t("Orders & Fulfilment"), description: t("Cancellations, returns and channels"), icon: PackageCheck },
  { path: "/insights", label: t("Insights & Reports"), title: t("Insights & Reports"), description: t("Calculated findings and rule-based recommendations"), icon: Lightbulb },
];

/** The data page is reached from the sidebar's dataset card, not from the main navigation. */
export const DATA_PAGE: NavItem = {
  path: "/data",
  label: t("Data source"),
  title: t("Data source"),
  description: t("Upload a sales file and choose what each column means"),
  icon: Database,
};

/** Explains every feature; listed in the sidebar under its own heading. */
export const HELP_PAGE: NavItem = {
  path: "/help",
  label: t("Help & Guide"),
  title: t("Help & Guide"),
  description: t("Every feature explained in simple words, with search"),
  icon: LifeBuoy,
};

/** Pages that are not a view of the data, so the date and region filters do not apply to them. */
export const PAGES_WITHOUT_FILTERS = [DATA_PAGE.path, HELP_PAGE.path];

export function findNavItem(pathname: string): NavItem {
  return [...NAV_ITEMS, DATA_PAGE, HELP_PAGE].find((item) => item.path === pathname) ?? NAV_ITEMS[0];
}
