import { ANALYTICS } from "./hi/analytics";
import { COMMON } from "./hi/common";
import { DATA } from "./hi/data";
import { HELP } from "./hi/help";
import { PRODUCTS } from "./hi/products";

/** Every Hindi text, keyed by the English text it replaces. */
export const HI: Record<string, string> = { ...COMMON, ...ANALYTICS, ...PRODUCTS, ...DATA, ...HELP };
