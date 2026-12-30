/** Plain-language explanations of every feature, shown and searched on the Help page. */

import { lang } from "../i18n";
import { HELP_TOPICS_HI } from "./helpTopics.hi";

export interface HelpTopic {
  id: string;
  category: string;
  title: string;
  /** One or more short paragraphs in everyday words. */
  body: string[];
  /** Optional numbered steps. */
  steps?: string[];
  /** Where in the app the feature is. */
  link?: { to: string; label: string };
  /** Extra words people may type when looking for this topic. */
  keywords: string[];
}

export const HELP_CATEGORIES = [
  "Getting started",
  "Filters",
  "Overview page",
  "Product Analytics",
  "Sales Analytics",
  "Orders & Fulfilment",
  "Insights & Reports",
  "Your own data",
  "Connect a store",
  "Words explained",
  "Problems",
] as const;

export const HELP_TOPICS: HelpTopic[] = [
  // ------------------------------------------------------------ Getting started
  {
    id: "what-is-this",
    category: "Getting started",
    title: "What is this website for?",
    body: [
      "It turns a list of orders into charts and numbers, so you can see how a shop is doing: how much it sold, which products sell best, where the buyers are, and how many orders were cancelled or returned.",
      "Every number is calculated from the order data that is loaded. Nothing is made up or estimated.",
    ],
    link: { to: "/", label: "Open the Overview" },
    keywords: ["about", "purpose", "dashboard", "introduction", "start", "what does it do"],
  },
  {
    id: "pages",
    category: "Getting started",
    title: "What is on each page?",
    body: ["The menu on the left has one page for each question you may have."],
    steps: [
      "Overview: the main numbers and charts in one place.",
      "Product Analytics: which products sell the most and earn the most.",
      "Sales Analytics: sales by day, month, weekday and place.",
      "Orders & Fulfilment: cancelled and returned orders, and order status.",
      "Insights & Reports: the main findings written as sentences, plus suggestions.",
      "Help & Guide: this page.",
    ],
    keywords: ["menu", "sidebar", "navigation", "tabs", "sections", "where"],
  },
  {
    id: "sample-data",
    category: "Getting started",
    title: "Whose data am I looking at?",
    body: [
      "When you first open the website it shows a sample: three months of orders (31 March to 29 June 2022) from one Indian clothing seller on Amazon.in.",
      "The name of the data in use is written under “Retail Analytics” at the top of the menu. The box at the bottom of the menu shows the dates it covers and how many order lines it has.",
      "You can replace the sample with your own file or your own store at any time.",
    ],
    link: { to: "/data", label: "Open Data source" },
    keywords: ["sample", "amazon", "india", "demo", "dataset", "data coverage", "example"],
  },
  {
    id: "language",
    category: "Getting started",
    title: "How do I change the language (English / हिन्दी)?",
    body: [
      "The website can be read in English or in Hindi. The switch is at the top right of every page, with the two names: English and हिन्दी.",
      "Press the language you want. The page loads again in that language, and your choice is remembered on this device for next time.",
      "Menus, cards, charts, tables, this guide, and the insights and recommendations all change. Your own data does not: product names, categories, states and cities stay exactly as they are written in your file. A few detailed error messages from the server also stay in English.",
    ],
    keywords: ["language", "hindi", "english", "translate", "translation", "switch language", "भाषा", "हिंदी", "हिन्दी", "bhasha"],
  },
  {
    id: "phone",
    category: "Getting started",
    title: "Using the website on a phone",
    body: [
      "On a small screen the menu is hidden. Tap the button with three lines at the top left to open it, choose a page, and the menu closes again.",
      "Wide tables can be moved sideways with your finger.",
    ],
    keywords: ["mobile", "small screen", "menu button", "hamburger", "tablet", "responsive"],
  },
  {
    id: "hover",
    category: "Getting started",
    title: "How do I read the exact number on a chart?",
    body: [
      "Move the mouse over a bar, a line or a dot (or tap it on a phone). A small box appears with the exact value.",
      "The numbers along the side of a chart are shortened to save space, for example 1.2M for 1,200,000.",
    ],
    keywords: ["tooltip", "hover", "exact value", "chart", "bar", "line", "details"],
  },

  // ------------------------------------------------------------ Filters
  {
    id: "date-filter",
    category: "Filters",
    title: "Show only some dates",
    body: [
      "The controls at the top of every page choose which orders are counted. Everything on the page changes to match: numbers, charts and tables.",
    ],
    steps: [
      "Open the first box (it says “All time”) and pick a month, or",
      "type or pick a start date and an end date in the two date boxes.",
      "To see everything again, choose “All time” or press Reset.",
    ],
    keywords: ["date", "month", "period", "range", "from", "to", "calendar", "all time", "time filter"],
  },
  {
    id: "region-filter",
    category: "Filters",
    title: "Show only one state or country",
    body: [
      "The box with the map pin lists every place in the data: states in the sample, countries or regions in other data. Pick one and the whole page shows only orders from there.",
      "If the data has no place column, this box is not shown.",
    ],
    keywords: ["state", "country", "region", "location", "place", "area", "geography filter"],
  },
  {
    id: "filters-stay",
    category: "Filters",
    title: "Filters stay when you change page, and can be shared",
    body: [
      "The dates and the place you chose are kept when you move to another page.",
      "They are also written into the address at the top of the browser. Copy that address to send someone exactly the view you see, or save it as a bookmark.",
    ],
    keywords: ["share", "link", "url", "bookmark", "keep", "remember", "address"],
  },
  {
    id: "refresh",
    category: "Filters",
    title: "What do Refresh and Reset do?",
    body: [
      "Refresh asks the server to read the data again and redraws the page. Use it if the data was changed by someone else.",
      "Reset appears when a filter is on. It removes the date and place filters so you see everything.",
    ],
    keywords: ["refresh", "reload", "reset", "clear filters", "update"],
  },
  {
    id: "no-data",
    category: "Filters",
    title: "A card says there is no data",
    body: [
      "It means no order matches the dates and place you chose. Choose a longer period or “All time”, or press Reset.",
    ],
    keywords: ["empty", "no data for this selection", "blank", "nothing", "no results"],
  },

  // ------------------------------------------------------------ Overview
  {
    id: "overview-cards",
    category: "Overview page",
    title: "The five boxes at the top of the Overview",
    body: ["Each box is one main number for the dates and place you chose."],
    steps: [
      "Total revenue: money from sales after taking away returns.",
      "Total orders: how many orders were placed and not cancelled.",
      "Average order value: the usual amount of one order.",
      "Total products: how many different products were sold.",
      "Return rate: what share of the money sold came back as returns.",
    ],
    link: { to: "/", label: "Open the Overview" },
    keywords: ["kpi", "cards", "total revenue", "net revenue", "total orders", "summary", "headline", "numbers", "refund"],
  },
  {
    id: "overview-charts",
    category: "Overview page",
    title: "The charts on the Overview",
    body: ["The Overview gives a short version of every other page."],
    steps: [
      "Daily revenue trend: sales for each day. The darker line is the 7-day average, which smooths out the ups and downs.",
      "Monthly revenue and monthly orders: one bar per month.",
      "Top 10 products and revenue by place: the biggest earners.",
      "Revenue distribution: how many orders were small, medium or large.",
      "Top-performing products: a table you can download with Export CSV.",
      "Recent business insights: the main findings in words.",
    ],
    link: { to: "/", label: "Open the Overview" },
    keywords: ["daily trend", "monthly revenue", "revenue distribution", "top products", "moving average", "7-day"],
  },
  {
    id: "faded-bars",
    category: "Overview page",
    title: "Why are some month bars lighter?",
    body: [
      "A lighter bar is a month with fewer than 15 days of data, usually the first or last month. It looks small only because it is not complete.",
      "Such months are left out when the website compares months or says which month was best.",
    ],
    keywords: ["faded", "light bar", "partial month", "incomplete", "pale", "trading days"],
  },

  // ------------------------------------------------------------ Products
  {
    id: "top-products",
    category: "Product Analytics",
    title: "Which products sell best?",
    body: [
      "Two charts answer this in two ways. “By quantity” counts units sold. “By revenue” counts money earned. A cheap product can sell many units and still earn little, so the two lists can differ.",
    ],
    link: { to: "/products", label: "Open Product Analytics" },
    keywords: ["best seller", "top 10", "quantity", "units", "popular", "best selling"],
  },
  {
    id: "concentration",
    category: "Product Analytics",
    title: "“Revenue from top 20% of products” and the curved chart",
    body: [
      "In most shops a small number of products earn most of the money. This number tells you how strong that is here. For example, 80% means the best fifth of the products earn four fifths of the money.",
      "The curved chart shows the same idea. The faster the curve rises on the left, the more the shop depends on a few products.",
      "“Products behind 80% of revenue” counts how many products are needed to reach 80% of the money.",
    ],
    link: { to: "/products", label: "Open Product Analytics" },
    keywords: ["pareto", "80/20", "concentration", "contribution", "curve", "top 20%", "dependence"],
  },
  {
    id: "category-variant",
    category: "Product Analytics",
    title: "Categories and sizes",
    body: [
      "“Revenue by category” compares product groups, such as kurtas and tops. “Units by size” (or another variant, such as colour) shows which sizes sell most.",
      "These charts appear only when the data has a category or a size column.",
    ],
    link: { to: "/products", label: "Open Product Analytics" },
    keywords: ["category", "size", "variant", "colour", "color", "group", "type"],
  },
  {
    id: "scatter",
    category: "Product Analytics",
    title: "The chart with many dots",
    body: [
      "Each dot is one product. Further right means more units sold. Higher up means more money earned.",
      "A dot high up but not far right is an expensive product. A dot far right but low is a cheap product that sells in large numbers.",
    ],
    link: { to: "/products", label: "Open Product Analytics" },
    keywords: ["scatter", "dots", "quantity versus revenue", "bubble", "points", "log scale"],
  },
  {
    id: "product-table",
    category: "Product Analytics",
    title: "Find one product in the product table",
    body: ["The table at the bottom of Product Analytics lists every product."],
    steps: [
      "Type part of the name or code in the search box to find a product.",
      "Click a column heading (for example Net revenue) to sort by it. Click again to reverse the order.",
      "Use the category box to see one category, and the rows box to show more rows per page.",
      "Press Export CSV to download the table and open it in Excel.",
    ],
    link: { to: "/products", label: "Open Product Analytics" },
    keywords: ["search product", "sort", "table", "ranking", "find", "next page", "rows", "pagination"],
  },

  // ------------------------------------------------------------ Sales
  {
    id: "sales-time",
    category: "Sales Analytics",
    title: "Sales by day and by month",
    body: [
      "The daily chart shows every day, so you can spot a sudden jump or drop. The monthly charts show revenue, number of orders and average order value for each month.",
      "Months are compared “per day” because months have different numbers of days.",
    ],
    link: { to: "/sales", label: "Open Sales Analytics" },
    keywords: ["trend", "daily", "monthly", "growth", "over time", "per trading day", "month comparison", "net revenue", "average order value"],
  },
  {
    id: "weekday",
    category: "Sales Analytics",
    title: "Which day of the week is best?",
    body: [
      "“Sales by weekday” shows the average sales on a Monday, a Tuesday and so on. “Weekday versus weekend” compares working days with Saturday and Sunday.",
      "Averages are used because the period may contain more Mondays than Sundays.",
    ],
    link: { to: "/sales", label: "Open Sales Analytics" },
    keywords: ["weekday", "weekend", "day of week", "monday", "sunday", "busiest day"],
  },
  {
    id: "places",
    category: "Sales Analytics",
    title: "Where are the buyers?",
    body: [
      "“Revenue by state” (or country) ranks the places by money earned, and “Top cities” lists the cities that buy the most.",
      "City names are typed by buyers, so the same city may be spelled in different ways. City totals can therefore be a little low.",
    ],
    link: { to: "/sales", label: "Open Sales Analytics" },
    keywords: ["state", "city", "country", "map", "geography", "location", "region revenue", "where"],
  },

  // ------------------------------------------------------------ Fulfilment
  {
    id: "status",
    category: "Orders & Fulfilment",
    title: "What happened to the orders?",
    body: [
      "The status chart puts every order line into a simple group: delivered, shipped, in transit, pending, returned, lost or damaged, or cancelled.",
      "This page shows more or less depending on the data. If the data has no status column, the page says which columns would add more.",
    ],
    link: { to: "/fulfilment", label: "Open Orders & Fulfilment" },
    keywords: ["status", "delivered", "shipped", "pending", "order outcome", "fulfilment", "fulfillment"],
  },
  {
    id: "cancellation-rate",
    category: "Orders & Fulfilment",
    title: "Cancellation rate",
    body: [
      "Out of every 100 order lines placed, how many were cancelled before shipping. A rate of 14% means 14 in every 100.",
      "It is counted in order lines, not in money, because a cancelled line often has no amount written on it.",
      "The page also shows the rate over time, by category and by place, so you can see where cancellations are highest.",
    ],
    link: { to: "/fulfilment", label: "Open Orders & Fulfilment" },
    keywords: ["cancelled", "canceled", "cancellation", "cancel rate", "lost orders"],
  },
  {
    id: "return-rate",
    category: "Orders & Fulfilment",
    title: "Return rate and “not recorded”",
    body: [
      "The return rate is the share of the money sold that came back because the goods were returned or refunded.",
      "Sometimes the data has no return information for one sales channel. In the sample, orders shipped by Amazon never show a return. The website notices this, writes “not recorded” for that channel and leaves it out of the return rate, so the rate is not made to look better than it is.",
    ],
    link: { to: "/fulfilment", label: "Open Orders & Fulfilment" },
    keywords: ["returns", "refund", "returned", "not recorded", "return rate", "missing returns", "merchant", "amazon"],
  },
  {
    id: "channels",
    category: "Orders & Fulfilment",
    title: "Channels and customer types",
    body: [
      "A channel is a way of selling or shipping, for example “shipped by Amazon” and “shipped by the seller”. The tables compare revenue, cancellations and returns between channels.",
      "Customer types compare groups of buyers, such as business buyers and ordinary consumers.",
    ],
    link: { to: "/fulfilment", label: "Open Orders & Fulfilment" },
    keywords: ["channel", "b2b", "business", "consumer", "customer type", "merchant", "segment"],
  },

  // ------------------------------------------------------------ Insights
  {
    id: "insights",
    category: "Insights & Reports",
    title: "What are the insights?",
    body: [
      "Insights are the main findings written as short sentences, for example the best month, the best product and the largest state.",
      "They are calculated from the data for the dates and place you chose. No artificial intelligence writes them, so they cannot invent anything.",
    ],
    link: { to: "/insights", label: "Open Insights & Reports" },
    keywords: ["insight", "findings", "ai", "generated", "summary", "key insights"],
  },
  {
    id: "recommendations",
    category: "Insights & Reports",
    title: "How are the recommendations chosen?",
    body: [
      "Each recommendation has a fixed rule. For example, “reduce returns” appears only when the return rate is above a set level. If the rule is not met, the recommendation is not shown.",
      "Under each one you see the numbers that caused it, and a priority: high, medium or low.",
      "They are suggestions to test, not proven facts. The data has no costs or profit, so it cannot prove what will earn more.",
    ],
    link: { to: "/insights", label: "Open Insights & Reports" },
    keywords: ["recommendation", "advice", "suggestion", "priority", "rule", "evidence", "what should i do"],
  },
  {
    id: "downloads",
    category: "Insights & Reports",
    title: "Download a table or a report",
    body: [
      "Buttons named “Export CSV” save the table beside them as a file you can open in Excel or Google Sheets.",
      "On Insights & Reports, “Download report” saves all insights and recommendations as one text file.",
      "Downloads use the dates and place you have chosen.",
    ],
    link: { to: "/insights", label: "Open Insights & Reports" },
    keywords: ["export", "csv", "download", "excel", "report", "save", "print"],
  },
  {
    id: "data-preparation",
    category: "Insights & Reports",
    title: "The “Data preparation” table",
    body: [
      "It shows what happened to every row of the original data: how many rows are sales, how many are cancelled or returned, and how many were left out and why (for example exact copies, or rows with no amount).",
      "The rows always add up to the total, so nothing disappears without a reason.",
    ],
    link: { to: "/insights", label: "Open Insights & Reports" },
    keywords: ["data quality", "cleaning", "duplicates", "excluded", "rows", "classified", "method"],
  },

  // ------------------------------------------------------------ Your own data
  {
    id: "upload",
    category: "Your own data",
    title: "Use my own file",
    body: ["You can replace the sample with your own orders. The file needs one row for each product in each order."],
    steps: [
      "Click “Use your own data” at the bottom of the menu.",
      "Drop a CSV or Excel (.xlsx) file in the dashed box, or press “Choose a file”.",
      "Check the table “What does each column mean?” and correct anything that is wrong.",
      "Choose the currency and a name, then press “Use this data in the dashboard”.",
    ],
    link: { to: "/data", label: "Open Data source" },
    keywords: ["upload", "import", "file", "csv", "excel", "xlsx", "my data", "own data", "change data"],
  },
  {
    id: "file-needs",
    category: "Your own data",
    title: "What must my file contain?",
    body: [
      "Only two things are required: a date for each order, and an amount (or a price for one unit).",
      "Everything else is optional: order number, product, category, size, state or country, city, channel, status and customer type. The more of these the file has, the more charts you get.",
      "Charts that need a column your file does not have are simply hidden.",
    ],
    link: { to: "/data", label: "Open Data source" },
    keywords: ["required", "columns", "format", "needs", "minimum", "optional", "missing charts", "hidden"],
  },
  {
    id: "column-mapping",
    category: "Your own data",
    title: "“What does each column mean?”",
    body: [
      "Every shop names its columns differently, so the website has to know which of your columns is the date, which is the amount and so on.",
      "It makes a first guess from the column names and shows example values beside each choice. Look through the list and change any choice that is wrong. Choose “Not in this data” when you have no such column.",
    ],
    link: { to: "/data", label: "Open Data source" },
    keywords: ["mapping", "columns", "match", "role", "guess", "wrong column", "not in this data"],
  },
  {
    id: "status-groups",
    category: "Your own data",
    title: "“What does each order status mean?”",
    body: [
      "If your file has a status column, each status is put into a group such as Delivered, Cancelled or Returned.",
      "Check the Cancelled and Returned ones most carefully: cancelled orders are not counted as sales, and returned orders are taken away from revenue.",
    ],
    link: { to: "/data", label: "Open Data source" },
    keywords: ["status group", "counts as", "cancelled", "returned", "delivered"],
  },
  {
    id: "back-to-sample",
    category: "Your own data",
    title: "Go back to the sample data",
    body: ["On the Data source page, press “Use the sample dataset” and confirm. Your own data is replaced by the sample."],
    link: { to: "/data", label: "Open Data source" },
    keywords: ["sample", "restore", "undo", "original", "reset data", "default"],
  },
  {
    id: "what-data-supports",
    category: "Your own data",
    title: "The coloured labels under “What this data supports”",
    body: [
      "A blue label means the data has that kind of information, so the related charts are shown. A grey label with “not in the data” means it is missing and those charts are hidden.",
    ],
    link: { to: "/data", label: "Open Data source" },
    keywords: ["supports", "capabilities", "labels", "chips", "not in the data", "grey"],
  },

  // ------------------------------------------------------------ Connect a store
  {
    id: "connect",
    category: "Connect a store",
    title: "Connect an online store instead of a file",
    body: [
      "The website can read the orders straight from a store, so you do not have to export a file each time.",
    ],
    steps: [
      "Open Data source and find “Connect a store or website”.",
      "Choose Shopify, WooCommerce, or “Any website (URL)”.",
      "Fill in the store address and its key, then press “Fetch orders”.",
      "Check the columns, as for a file, and press “Use this data in the dashboard”.",
    ],
    link: { to: "/data", label: "Open Data source" },
    keywords: ["connect", "shopify", "woocommerce", "integration", "api", "store", "website", "link shop"],
  },
  {
    id: "keys",
    category: "Connect a store",
    title: "Where do I get the key or token?",
    body: [
      "A key is a long password that lets the website read your orders. Ask for a read-only key, so nothing in your store can be changed.",
    ],
    steps: [
      "Shopify: Settings → Apps → Develop apps → create an app that may read orders, then copy its Admin API access token.",
      "WooCommerce: WooCommerce → Settings → Advanced → REST API → Add key with Read permission. You get a consumer key and a consumer secret.",
      "Any website: ask the person who built the shop for the address that returns orders and for its key, if it needs one.",
    ],
    link: { to: "/data", label: "Open Data source" },
    keywords: ["token", "api key", "password", "consumer key", "secret", "access token", "credentials", "read only"],
  },
  {
    id: "sync",
    category: "Connect a store",
    title: "Get new orders: Sync now and automatic sync",
    body: [
      "After a store is connected, a “Connected to …” card appears on the Data source page.",
      "“Sync now” reads the store again and brings in new orders. “Sync automatically” does the same on a timer, for example every hour.",
      "If a sync fails, the dashboard keeps the last good data and the card tells you why.",
    ],
    link: { to: "/data", label: "Open Data source" },
    keywords: ["sync", "update", "new orders", "automatic", "refresh store", "timer", "every hour", "failed", "shopify", "woocommerce"],
  },
  {
    id: "disconnect",
    category: "Connect a store",
    title: "Is my key safe, and how do I remove it?",
    body: [
      "The key is kept on the server so it can sync later. It is never shown again on any page.",
      "Press “Disconnect” to delete it. The data already in the dashboard stays until you replace it. Uploading a file or going back to the sample also deletes the key.",
      "This website has no login yet, so use it only on your own computer or a network you trust.",
    ],
    link: { to: "/data", label: "Open Data source" },
    keywords: ["disconnect", "security", "safe", "delete key", "privacy", "remove store", "login"],
  },

  // ------------------------------------------------------------ Words explained
  {
    id: "gross-net",
    category: "Words explained",
    title: "Gross revenue and net revenue",
    body: [
      "Gross revenue is all the money from orders that were not cancelled.",
      "Net revenue is gross revenue minus the money given back for returns. Example: 100,000 sold and 6,000 returned gives a net revenue of 94,000.",
      "“Total revenue” on the Overview is net revenue.",
    ],
    keywords: ["gross", "net", "revenue", "sales", "turnover", "difference", "total revenue", "income", "refund", "returns value"],
  },
  {
    id: "aov",
    category: "Words explained",
    title: "Average order value and median order",
    body: [
      "Average order value is the money sold divided by the number of orders. If 10 orders bring in 5,000, the average is 500.",
      "The median is the order in the middle when all orders are lined up from smallest to largest. A few very large orders pull the average up but hardly move the median, so the median often describes a typical order better.",
    ],
    keywords: ["aov", "average", "median", "mean", "typical order", "order value", "basket"],
  },
  {
    id: "order-vs-line",
    category: "Words explained",
    title: "Order, order line and units",
    body: [
      "An order is one purchase. An order line is one product inside that purchase. Units are how many pieces were bought.",
      "Example: one order with 2 shirts and 1 scarf is 1 order, 2 order lines and 3 units.",
    ],
    keywords: ["order line", "units", "quantity", "items", "difference", "lines placed", "billed"],
  },
  {
    id: "product-sku",
    category: "Words explained",
    title: "Product, SKU and variant",
    body: [
      "A product is one design or item. A variant is a version of it, such as a size or colour. A SKU is the code for one exact variant.",
      "Example: a blue shirt is one product. The blue shirt in size M is one SKU.",
    ],
    keywords: ["sku", "style", "variant", "size", "product code", "stock keeping unit"],
  },
  {
    id: "money-format",
    category: "Words explained",
    title: "K, M, L and Cr after a number",
    body: [
      "Large amounts are shortened. K means thousand and M means million: 108.2K is 108,200.",
      "For Indian rupees the Indian system is used: L means lakh (100,000) and Cr means crore (10,000,000). So ₹7.03 Cr is ₹7,03,00,000.",
      "The currency sign comes from the data in use.",
    ],
    keywords: ["lakh", "crore", "cr", "million", "thousand", "k", "m", "l", "currency", "rupee", "short numbers"],
  },
  {
    id: "share-percent",
    category: "Words explained",
    title: "“Share” and percentages",
    body: [
      "A share says how big one part is compared with the whole. If a state has a 20% revenue share, 20 out of every 100 rupees came from that state.",
      "A rate works the same way: a 5% return rate means 5 out of every 100 came back.",
    ],
    keywords: ["percent", "percentage", "share", "rate", "%", "proportion", "revenue share"],
  },

  // ------------------------------------------------------------ Problems
  {
    id: "api-down",
    category: "Problems",
    title: "“The analytics API is not available” or “Could not load”",
    body: [
      "The page could not reach the server that does the calculations. Check that the server is running, then press “Try again” or reload the page.",
      "If only one card shows the message, press Refresh at the top.",
    ],
    keywords: ["error", "not available", "could not load", "server", "offline", "broken", "not working", "try again"],
  },
  {
    id: "upload-problem",
    category: "Problems",
    title: "My file or store was not accepted",
    body: [
      "A red box explains the reason. The dashboard keeps the data it had before, so nothing is lost.",
    ],
    steps: [
      "“Choose the order date and an amount”: pick those two columns in the table.",
      "The date column does not contain dates: pick another column, or choose the right date format under Details.",
      "“Refused the credentials”: the store key is wrong or may not read orders.",
      "“Local or private network address”: the server does not call addresses inside your own network unless it is set up to allow it.",
    ],
    link: { to: "/data", label: "Open Data source" },
    keywords: ["rejected", "this did not work", "cannot be used", "error", "wrong date", "credentials", "401", "failed upload"],
  },
  {
    id: "numbers-differ",
    category: "Problems",
    title: "The numbers do not match my own report",
    body: ["The usual reasons are:"],
    steps: [
      "A date or place filter is on. Press Reset.",
      "Cancelled orders are not counted as sales here.",
      "Returns are taken away from total revenue.",
      "Amounts are before tax and shipping when the data comes from a connected store.",
      "Exact copies of a row are removed, unless you switched that off when loading the data.",
    ],
    keywords: ["different", "mismatch", "wrong numbers", "do not match", "compare", "tax", "shipping", "duplicates", "net revenue", "refund", "cancelled"],
  },
];

/**
 * The topics in the language of this page load. In Hindi the text comes from ./helpTopics.hi.ts;
 * `id`, `category` (the English key) and `link.to` stay as they are, and a topic without a Hindi
 * version is shown in English. The English keywords are kept so an English word still finds the topic.
 */
export function localizedTopics(): HelpTopic[] {
  if (lang !== "hi") return HELP_TOPICS;
  return HELP_TOPICS.map((topic) => {
    const hindi = HELP_TOPICS_HI[topic.id];
    if (!hindi) return topic;
    return {
      ...topic,
      title: hindi.title,
      body: hindi.body,
      steps: topic.steps && (hindi.steps ?? topic.steps),
      link: topic.link && { to: topic.link.to, label: hindi.linkLabel ?? topic.link.label },
      keywords: [...new Set([...hindi.keywords, ...topic.keywords])],
    };
  });
}
