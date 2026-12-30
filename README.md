# E-commerce Analytics Platform

An interactive sales analytics dashboard that works on **any table of orders**. Upload a CSV or Excel file, or connect a store (Shopify, WooCommerce, or any address that returns orders), confirm which column is the date, the amount, the product and so on, and every page recalculates for that file. No code changes are needed to switch datasets.

It ships with a sample dataset from an Indian online store: three months of orders (31 March to 29 June 2022) from one apparel seller on Amazon.in, taken from the public [E-Commerce Sales Dataset](https://www.kaggle.com/datasets/thedevastator/unlock-profits-with-e-commerce-sales-data) on Kaggle. A React dashboard talks to a FastAPI service, and the service calculates every number from the cleaned data with Pandas, using the same analysis code as the project's Jupyter notebook.

![Overview page](docs/screenshots/overview.png)

The project has two parts:

| Part | What it is | Where to read more |
|---|---|---|
| Analysis | A Jupyter notebook and a small Python package that clean the data and work through product, time, geography, cancellation and return analysis | [analysis/README.md](analysis/README.md) |
| Platform | A FastAPI backend and a React frontend that present the same analysis as a filterable dashboard | This file |

## Contents

- [Features](#features)
- [Using your own data](#using-your-own-data)
- [Screenshots](#screenshots)
- [Tech stack](#tech-stack)
- [Architecture](#architecture)
- [Folder structure](#folder-structure)
- [Running the platform](#running-the-platform)
- [API documentation](#api-documentation)
- [Dataset](#dataset)
- [Analysis methodology](#analysis-methodology)
- [Languages](#languages)
- [Tests and checks](#tests-and-checks)
- [Limitations](#limitations)

## Features

- **Bring your own data**: upload a CSV, TSV or Excel file on the Data source page. The columns are detected, you confirm them, and the dashboard switches to the new file. See [Using your own data](#using-your-own-data).
- **Connect a store**: fetch orders directly from Shopify, WooCommerce or any URL that returns JSON or CSV, then sync again with one click or on a timer. See [Connecting a store or website](#connecting-a-store-or-website).
- **Five analytics pages**: Overview, Product Analytics, Sales Analytics, Orders & Fulfilment, and Insights & Reports.
- **Help & Guide**: a searchable page that explains every feature and term in simple words, for people who are new to the dashboard. The text is in `frontend/src/content/helpTopics.ts`; add a topic there when you add a feature.
- **English and Hindi**: a language switch (English / हिन्दी) at the top of every page. Menus, cards, charts, tables, the Help guide, and the insights and recommendations all change; the choice is remembered in the browser. See [Languages](#languages).
- **Global filters**: a date range (with presets for each month in the data) and a region filter (state, country or whatever the file has) apply to every chart, table and KPI. The filters are stored in the page address, so a filtered view can be bookmarked or shared.
- **Product analytics**: top products by quantity and revenue, revenue by category, units by variant (size, colour), a revenue concentration curve, quantity versus revenue, and a searchable, sortable product table with a category filter.
- **Sales analytics**: monthly revenue, orders and average order value; daily revenue with a moving average; sales by weekday; weekday versus weekend; revenue by region and top cities.
- **Orders and fulfilment**: what happened to every order line, the cancellation rate over time and by category and region, the return rate by category, and comparisons by sales channel and customer type.
- **Insights and recommendations**: calculated by fixed rules from the data. Each recommendation lists the figures that triggered it and appears only when its threshold is met. No language model is involved.
- **Exports**: tables download as CSV, and the insights download as a Markdown report.
- **Cancellations and returns handled explicitly**: cancelled orders are kept in their own dataset and analysed, returned orders and refund rows are subtracted to give net revenue, and nothing is dropped silently.
- **Currency-aware**: amounts are shown in the dataset's currency (rupees in lakh and crore, other currencies in K and M).
- **Loading, empty and error states** on every card, and a layout that works from phone width upwards.

There is no customer page (no repeat-customer, RFM or cohort analysis): the sample dataset has no customer ID. The Orders & Fulfilment page takes its place.

## Using your own data

Open **Use your own data** at the bottom of the sidebar (or go to `/data`).

![Choosing what each column means](docs/screenshots/data-mapping.png)

1. **Upload** a `.csv`, `.tsv`, `.txt` or `.xlsx` file with one row per order line. The limit is 200 MB.
2. **Confirm the columns.** The app suggests which column fills each role from the column names and values, and shows example values beside each choice. Correct anything it got wrong, and choose the currency and a name. If the file has an order status column, you also confirm which statuses mean cancelled, returned, delivered and so on.
3. **Apply.** The file is cleaned, a summary shows how every row was classified, and all pages switch to the new data. If the mapping cannot work (for example the date column does not contain dates), the problems are listed and the current data stays as it was.

The roles a column can fill:

| Role | Required | What it enables |
|---|---|---|
| Order date | Yes | Everything; the date filter |
| Line amount | Yes, unless there is a unit price | Revenue |
| Unit price | No | Revenue as quantity x price when there is no amount |
| Quantity | No | Units sold. Each row counts as one unit without it |
| Order ID | No | Order counts and order value. Each row is its own order without it |
| Product, product name, SKU | No | Product rankings, concentration curve, product table |
| Category | No | Category charts and the category filter |
| Variant | No | Units by size, colour or similar |
| Region, city | No | The region filter, regional charts, top cities |
| Channel | No | Channel comparison |
| Order status | No | Status breakdown, cancellations and returns |
| Customer type | No | Business versus consumer comparison |

Charts and tables that need a column the file does not have are hidden, and the Data source page lists what the current file supports.

How cancellations and returns are found:

- With a **status column**, each status is put in a group (Delivered, Shipped, Cancelled, Returned, ...). The app suggests the groups from the wording and you can change them.
- Rows with a **negative quantity or amount** are treated as refunds and subtracted from net revenue.
- If one sales channel has no returns at all although many would be expected at the other channels' rate, the app treats return data as missing for that channel, says so, and leaves it out of return rates.

The upload was tested with a second, unrelated public dataset (UCI Online Retail: 541,909 rows, Excel, British pounds, countries instead of states, refunds as negative quantities, no status or category) without changing any code.

Things to know:

- One dataset is active at a time, for everyone using the server. Uploading replaces it; **Use the sample dataset** switches back.
- Rules specific to one file are not guessed. For example, a "postage" line is counted as a product unless you remove it from the file first.
- The upload endpoint has no login. Run the app on your own machine or a trusted network.

### Connecting a store or website

Instead of exporting a file, the app can fetch the orders itself. On the Data source page choose a source under **Connect a store or website**, fill in its address and key, and press **Fetch orders**. The orders arrive as a table and go through the same column-mapping screen as an uploaded file. Once you confirm it, the connection is saved and a **Connected to ...** card appears with **Sync now**, an automatic sync interval (off, 15 minutes, hourly, 6-hourly, daily) and **Disconnect**.

| Source | What you enter | Where to get it |
|---|---|---|
| Shopify | The shop's `myshopify.com` address and an Admin API access token | Shopify admin → Settings → Apps → Develop apps → create an app with the `read_orders` scope. Shopify returns about the last 60 days of orders unless the app also has `read_all_orders` |
| WooCommerce | The site address (https) and a consumer key and secret | WooCommerce → Settings → Advanced → REST API → Add key, with **Read** permission |
| Any website (URL) | An address that returns orders as JSON or as a CSV / Excel file, and optionally a bearer token, an API key header, or a user name and password | Your shop's developer, or another platform's export or reporting link |

What each connector does with the orders:

- **Shopify and WooCommerce** produce one row per line item with a known layout, so the columns are filled in for you. Amounts are after discounts and before tax and shipping. Cancelled orders are kept as cancellations. Shopify refunds become negative rows for the refunded items; a WooCommerce partial refund becomes one negative "(Partial refund)" row, because WooCommerce lists only its total with the order. Shopify test orders and WooCommerce drafts are left out.
- **Any website** knows nothing in advance. For JSON it finds the list of orders in the answer, follows "next page" links, flattens nested fields (`customer.country`) and splits an order's list of items into one row per item (`item.title`, `item.price`). Order-level totals then repeat on every row, so they are not suggested as the line amount. You confirm the columns as for a file.

How a sync works: the whole order list is fetched again and cleaned with the saved column mapping, then swapped in. If a sync fails (key revoked, site down), the dashboard keeps the data from the last successful sync and the card shows the reason.

Security, which matters once real keys are involved:

- **Use a read-only key.** The connectors only ever read orders.
- The key is sent to the backend and saved there (`connection.json` beside the active dataset, readable by the service account only) so that it can sync later. No endpoint returns it and the page forgets it after the fetch. **Disconnect**, uploading a file, or going back to the sample deletes it. It is stored unencrypted, so protect the server and its Docker volume.
- **The app has no login.** Anyone who can reach it can trigger a sync or replace the data. Keep it on your own machine or a trusted network until authentication is added.
- The backend refuses to call local and private network addresses, because the address comes from a form. To connect to a shop on your own machine or network, set `CONNECTOR_ALLOW_PRIVATE_HOSTS=true`.
- Buyer names, emails and street addresses are not kept: the Shopify and WooCommerce connectors take only the city, region and country. With **Any website**, every field the address returns is in the fetched table while you map it, but only the mapped columns are stored.

How far this was tested: the Shopify and WooCommerce connectors were run against simulated stores that answer in the shape those APIs document, not against live stores, because that needs real store credentials. The **Any website** connector was also run end to end in the browser against a small local shop API (connect, wrong key, sync after new orders, disconnect).

Adding another platform means adding one module in `backend/app/services/connectors/` that returns a table of order lines, and listing it in that folder's `__init__.py`. Nothing else changes.

## Languages

The dashboard can be read in English or Hindi. The switch is in the top bar; the page reloads in the chosen language and the choice is stored in the browser.

How it works:

- In the frontend, English text is written in the code and wrapped in `t("...")` (see `frontend/src/i18n/index.ts`). The Hindi text is looked up in the dictionaries in `frontend/src/i18n/hi/`, where the English text is the key. Text without a Hindi entry is shown in English, so nothing goes blank. The Hindi help topics are in `frontend/src/content/helpTopics.hi.ts`.
- The insight and recommendation sentences are written by the server. `GET /api/insights` and `GET /api/insights/report` accept `lang=en` (default) or `lang=hi`; the Hindi wording is in `backend/app/services/insight_text.py`. Both languages are filled with the same calculated numbers, and a test checks this.
- Dates and month names follow the language. Amounts in rupees use करोड़, लाख and हज़ार in Hindi. Digits stay 0-9.

What is not translated: your own data (product names, categories, states, cities, channel names, column names of your file), detailed error messages from the server (for example why a file or a store address was refused), the notes shown after fetching from a store, and the interactive API documentation at `/docs`.

To add or change text: write `t("New text")` in the component and add `"New text": "नया पाठ"` to a file in `frontend/src/i18n/hi/`. In Hindi mode, `window.__untranslated` in the browser console lists any English text that was shown without a Hindi entry.

## Screenshots

| Product Analytics | Sales Analytics |
|---|---|
| ![Product Analytics](docs/screenshots/products.png) | ![Sales Analytics](docs/screenshots/sales.png) |

| Orders & Fulfilment | Insights & Reports |
|---|---|
| ![Orders and Fulfilment](docs/screenshots/fulfilment.png) | ![Insights and Reports](docs/screenshots/insights.png) |

| Data source (upload your own file) |
|---|
| ![Data source](docs/screenshots/data-source.png) |

## Tech stack

| Layer | Technology |
|---|---|
| Frontend | React 19, TypeScript, Vite, Tailwind CSS 4, Recharts, Lucide React, React Router, Axios |
| Backend | Python, FastAPI, Pydantic, Uvicorn |
| Analytics | Pandas, NumPy |
| Data | Cleaned order lines stored as one compressed CSV; no database |
| Analysis | Jupyter, Matplotlib, Seaborn |
| Tests | pytest, FastAPI TestClient |
| Packaging | Docker, Docker Compose, nginx (serves the built frontend) |

## Architecture

```mermaid
flowchart LR
    subgraph Browser
        UI["React dashboard<br/>pages, charts, tables"]
        Filters["Filters<br/>(date range, region)<br/>kept in the URL"]
        Upload["Data source page<br/>upload or connect a store<br/>+ column mapping"]
        Client["services/api.ts<br/>typed Axios client"]
        Filters --> UI --> Client
        Upload --> Client
    end

    subgraph Backend["FastAPI backend"]
        Routes["api/routes<br/>validation, Pydantic schemas"]
        Services["services<br/>analytics, products,<br/>fulfilment, insights, datasets"]
        Connectors["connectors<br/>Shopify, WooCommerce, any URL"]
        Store["DataStore<br/>data in memory +<br/>cache per filter combination"]
        Routes --> Services --> Store
    end

    subgraph Analysis["Analysis package (analysis/src/)"]
        Profile["dataset_profile.py<br/>column roles, detection"]
        Cleaning["data_cleaning.py"]
        Calc["sales_analysis.py"]
    end

    Client -- "HTTP / JSON" --> Routes
    Services --> Calc
    Services --> Profile --> Cleaning
    Store --> Processed[("active dataset<br/>order_lines.csv.gz<br/>profile.json")]
    Cleaning -. "on upload or sync" .-> Processed
    Stores[("Store APIs")] -- "orders" --> Connectors --> Profile
    Sample[("bundled sample<br/>Amazon India report")] -. "first start / restore" .-> Processed
    Notebook["Jupyter notebook"] --> Calc
```

How a request is served:

1. On start-up the backend loads the active dataset into memory once (the sample, if nothing has been uploaded) and splits it into sales, returns and cancellations. Its *profile* records which column filled which role, the currency and the display names.
2. Each request carries the filters as query parameters. The route validates them and asks for a *view* of the data for that filter combination.
3. A view calculates its tables (orders, products, categories, months, regions, channels) only when first needed and keeps them. Views are cached per filter combination, so repeating a request, or opening another page with the same filters, does not recalculate anything.
4. The services shape the tables into Pydantic response models. The calculations themselves are the functions in [analysis/src/sales_analysis.py](analysis/src/sales_analysis.py), which the notebook also uses, so the dashboard and the notebook cannot drift apart.
5. An upload is read once, cleaned with the confirmed profile, written to disk and swapped in as the active dataset; the caches are then cleared.

## Folder structure

```
.
├── backend/
│   ├── app/
│   │   ├── api/
│   │   │   ├── deps.py              # filter parsing and validation
│   │   │   └── routes/              # overview, sales, products, fulfilment, insights, datasets, connections
│   │   ├── core/config.py           # settings from environment variables
│   │   ├── schemas/                 # Pydantic request and response models
│   │   ├── services/                # data_store, analytics, product, fulfilment, insight, dataset, connection services
│   │   ├── services/connectors/     # one module per store type: shopify, woocommerce, generic (any URL)
│   │   ├── data/sample/             # bundled sample dataset (cleaned, compressed CSV + profile)
│   │   ├── data/processed/          # the dataset in use (created at run time, not committed)
│   │   ├── data/uploads/            # an uploaded file waiting for its mapping (not committed)
│   │   └── main.py                  # app, CORS, error handlers
│   ├── scripts/build_processed_data.py
│   ├── tests/                       # unit and API tests
│   ├── requirements.txt
│   ├── .env.example
│   └── Dockerfile
├── frontend/
│   ├── src/
│   │   ├── components/              # ui, charts, dashboard, tables, layout, data (store connection)
│   │   ├── pages/                   # Overview, Products, Sales, Fulfilment, Insights, DataSource, Help
│   │   ├── content/                 # the Help page's topics
│   │   ├── services/api.ts          # the only place that calls the API
│   │   ├── hooks/                   # filters context, data-fetching hooks
│   │   ├── types/                   # TypeScript types for every API response
│   │   └── utils/                   # formatting, CSV export
│   ├── .env.example
│   ├── nginx.conf
│   └── Dockerfile
├── analysis/
│   ├── notebooks/                   # ecommerce_sales_analysis.ipynb
│   ├── src/                         # analysis package: loading, dataset profile, cleaning, analysis, charts
│   ├── dataset/                     # Amazon Sale Report.csv (raw data)
│   ├── visualizations/              # charts saved by the notebook
│   ├── requirements.txt             # libraries for the notebook
│   └── README.md                    # the analysis project's own README
├── reports/                         # business_insights.md, key_metrics.csv
├── docs/screenshots/                # images used in this README
├── docker-compose.yml
├── docker-compose.hostnet.yml       # optional: run on the host network (firewall/VPN workaround)
├── .gitignore
└── README.md
```

The backend imports the analysis package in `analysis/src/` directly, so the calculations exist in one place only.

## Running the platform

### With Docker

Requires Docker with the Compose plugin.

```bash
docker compose up --build
```

- Dashboard: http://localhost:5173
- API: http://localhost:8000
- Swagger UI: http://localhost:8000/docs

The backend image contains the cleaned sample data, so the raw CSV is not needed to run the containers. A dataset you upload is kept in a Docker volume (`dataset`) and survives restarts; `docker compose down -v` removes it.

**If the build cannot reach the internet, or the pages never load:** some firewalls and VPNs block Docker's bridge network on Linux. Use the host-network override instead; the addresses stay the same.

```bash
docker compose -f docker-compose.yml -f docker-compose.hostnet.yml up --build -d
```

Stop the containers with `docker compose down`.

### Without Docker

Requires Python 3.11 or newer and Node.js 20 or newer. Run the two services in separate terminals.

**Backend**

```bash
python -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -r backend/requirements.txt

cd backend
uvicorn app.main:app --reload --port 8000
```

The API is then at http://localhost:8000 and its documentation at http://localhost:8000/docs.

**Frontend**

```bash
cd frontend
cp .env.example .env                 # sets VITE_API_BASE_URL=http://localhost:8000
npm install
npm run dev
```

The dashboard is then at http://localhost:5173.

| Command (in `frontend/`) | What it does |
|---|---|
| `npm run dev` | Development server with hot reload |
| `npm run build` | Type-check and build the production bundle into `dist/` |
| `npm run typecheck` | Type-check only |
| `npm run preview` | Serve the production bundle locally |

### Configuration

| Variable | Where | Default | Purpose |
|---|---|---|---|
| `VITE_API_BASE_URL` | `frontend/.env` | `http://localhost:8000` | Address the browser uses to reach the API |
| `CORS_ORIGINS` | `backend/.env` | `http://localhost:5173,http://127.0.0.1:5173` | Origins allowed to call the API |
| `ANALYSIS_ROOT` | `backend/.env` | `analysis/` | Folder containing `src/` and `dataset/` |
| `RAW_DATA_PATH` | `backend/.env` | `analysis/dataset/Amazon Sale Report.csv` | Raw export used to rebuild the sample |
| `PROCESSED_DIR` | `backend/.env` | `backend/app/data/processed` | The dataset in use |
| `SAMPLE_DIR` | `backend/.env` | `backend/app/data/sample` | The bundled sample dataset |
| `UPLOADS_DIR` | `backend/.env` | `backend/app/data/uploads` | Where an upload waits for its mapping |
| `MAX_UPLOAD_MB` | `backend/.env` | `200` | Largest accepted upload, and the most a store fetch may download |
| `CONNECTOR_ALLOW_PRIVATE_HOSTS` | `backend/.env` | `false` | Allow connecting to local and private network addresses |
| `CONNECTOR_TIMEOUT_SECONDS` | `backend/.env` | `30` | How long to wait for a store to answer one request |
| `CONNECTOR_MAX_PAGES` | `backend/.env` | `2000` | Most pages read from a store in one fetch |
| `VIEW_CACHE_SIZE` | `backend/.env` | `64` | Filter combinations kept in memory |

### Rebuilding the sample dataset

The sample in `backend/app/data/sample/` is created from the raw CSV by the cleaning code in [analysis/src/data_cleaning.py](analysis/src/data_cleaning.py). When `backend/app/data/processed/` is empty, the backend copies the sample into it on start-up. To rebuild the sample by hand (this also makes it the active dataset):

```bash
cd backend
python -m scripts.build_processed_data
```

If `analysis/dataset/Amazon Sale Report.csv` is missing, download the dataset from the [Kaggle page](https://www.kaggle.com/datasets/thedevastator/unlock-profits-with-e-commerce-sales-data), unzip it and place `Amazon Sale Report.csv` in `analysis/dataset/`.

## API documentation

Interactive documentation is generated by FastAPI at http://localhost:8000/docs (Swagger UI) and http://localhost:8000/redoc.

Every analytics endpoint accepts the same three optional filters:

| Parameter | Format | Meaning |
|---|---|---|
| `start_date` | `YYYY-MM-DD` | First day to include |
| `end_date` | `YYYY-MM-DD` | Last day to include |
| `region` | text | A value of the dataset's region column (a state in the sample), as listed by `/api/meta` |

A start date after the end date, or a region that is not in the data, returns `422` with an explanation. A selection that contains no sales returns `200` with empty lists and zero totals.

| Endpoint | Returns | Extra parameters |
|---|---|---|
| `GET /api/overview` | Headline KPIs: revenue, orders, products, order value, cancellation and return rates | |
| `GET /api/sales/monthly` | Revenue, orders and order value by month, with partial months flagged | |
| `GET /api/sales/regions` | Revenue, orders and cancellation rate by region, and the top 15 cities | |
| `GET /api/sales/trends` | Daily revenue with moving average, weekday pattern, weekday versus weekend | |
| `GET /api/sales/order-value-distribution` | Number of orders in each order-value band | |
| `GET /api/products/top` | Top products | `sort_by` = `revenue` or `quantity`, `limit` |
| `GET /api/products/performance` | Product table, summary and revenue concentration curve | `sort_by`, `order`, `search`, `category`, `limit`, `offset` |
| `GET /api/products/categories` | Revenue by category and units by variant | |
| `GET /api/fulfilment/summary` | Order statuses, comparison by channel and by customer type | |
| `GET /api/fulfilment/cancellations` | Cancellation rate by day, category and region; return rate by category | |
| `GET /api/insights` | Calculated insights and rule-based recommendations | `lang` (`en` or `hi`) |
| `GET /api/insights/report` | The same insights as a Markdown file | `lang` (`en` or `hi`) |
| `GET /api/meta` | The active dataset (name, currency, display names, what it supports), date range, region and category lists, and the data-quality log | no filters |
| `POST /api/refresh` | Reloads the data from disk and clears cached results | no filters |
| `GET /health` | Liveness check | no filters |

Example:

```bash
curl "http://localhost:8000/api/overview?region=Karnataka&start_date=2022-05-01&end_date=2022-05-31"
```

Changing the dataset:

| Endpoint | What it does |
|---|---|
| `GET /api/datasets/current` | Describes the active dataset |
| `POST /api/datasets/inspect` | Step 1: upload a file (`multipart/form-data`, field `file`). Returns its columns with example values, a suggested mapping and any problems. Nothing changes yet |
| `GET /api/datasets/status-values` | The distinct values of a column of the uploaded file, with suggested status groups |
| `POST /api/datasets/activate` | Step 2: send the confirmed mapping. The file is cleaned and becomes the active dataset, or `422` lists what is wrong and nothing changes |
| `POST /api/datasets/sample` | Switch back to the bundled sample |

```bash
curl -F "file=@orders.csv" http://localhost:8000/api/datasets/inspect
```

Connecting a store:

| Endpoint | What it does |
|---|---|
| `GET /api/connectors` | The sources that can be connected and the fields each one needs |
| `POST /api/connectors/fetch` | Step 1: fetch orders (`{"connector": "shopify", "config": {...}}`). Returns the same answer as `/api/datasets/inspect`; confirm it with `POST /api/datasets/activate`, which also saves the connection |
| `GET /api/connection` | The connected store, its last sync and the automatic sync interval. Never includes the key |
| `POST /api/connection/sync` | Fetch the orders again and rebuild the data with the saved mapping |
| `POST /api/connection/auto-sync` | Set the interval in minutes (`0`, `15`, `60`, `360` or `1440`) |
| `POST /api/connection/disconnect` | Delete the saved key. The data stays |

## Dataset

This section describes the bundled sample. `Amazon Sale Report.csv` from the Kaggle [E-Commerce Sales Dataset](https://www.kaggle.com/datasets/thedevastator/unlock-profits-with-e-commerce-sales-data) holds 128,975 order lines placed on Amazon.in between 31 March and 29 June 2022 with one Indian clothing seller (kurtas, sets, western dresses, tops and more). Each line has an order ID, date, status, fulfilment channel, style, SKU, category, size, quantity, amount in INR, delivery city and state, and a business-buyer flag.

Every raw row is classified:

| Classified as | Rows | Used for |
|---|---|---|
| Shipped, delivered, in transit or pending | 106,011 | Sales |
| Shipped, then returned, rejected, lost or damaged | 2,057 | Sales (gross) and returns |
| Cancelled before shipping | 18,329 | Cancellation analysis |
| No quantity or no amount, not cancelled | 2,572 | Excluded |
| Exact duplicate rows | 6 | Removed |

The rows add up to the original 128,975.

Headline figures for the full dataset, as returned by the API and matched against the notebook:

| Metric | Value |
|---|---|
| Net revenue (sales minus recorded returns) | ₹7,02,83,067 (₹7.03 crore) |
| Gross revenue | ₹7,16,70,759 (₹7.17 crore) |
| Orders | 100,727 |
| Products (styles) | 1,369 |
| Average order value | ₹711.53 |
| Cancellation rate | 14.5% of order lines |
| Return rate where returns are recorded (merchant-fulfilled orders) | 6.6% |

## Analysis methodology

The full reasoning for each cleaning decision is in the notebook and summarised in [analysis/README.md](analysis/README.md). The definitions the dashboard relies on, with the sample dataset as the example:

- **Revenue**: the amount of an order line (or quantity x unit price when the file has no amount). *Gross revenue* is the total of all lines that were not cancelled, *returns* is the (negative) total of lines that were shipped and came back plus any refund rows, and *net revenue* is the two added together. Rankings use net revenue.
- **Channels without return data.** In the sample, returns are recorded only for merchant-fulfilled orders: for orders fulfilled by Amazon (70.6% of gross revenue) the file stops at "Shipped". The app detects this from the data (a channel with no returned line although at least ten would be expected at the other channels' rate), quotes return rates for the remaining channels only and shows "not recorded" for the silent one. Net revenue is overstated by whatever the unseen returns are.
- **Cancellation rate**: cancelled order lines divided by all lines placed. It is counted in lines, not money, because many cancelled lines carry no amount.
- **Orders**: distinct order IDs among lines that were not cancelled. Average order value is gross revenue divided by orders.
- **Products**: a product is one value of the column chosen as the product (a style code in the sample); its variants (SKUs) are combined.
- **Regions and cities**: buyers often type these, so spellings vary. Differences in letter case are merged for every file. The sample additionally has a list of known misspellings and old names for Indian states and cities; an uploaded file does not, so clean such names in the file if they matter.
- **Partial months**: in the sample, March 2022 has one day of data. Months with fewer than 15 trading days are drawn differently in charts and left out of month comparisons and growth figures. Months are compared per trading day.
- **Revenue concentration**: products are ranked by net revenue to show how much of the total the top 20% generate.
- **Small groups**: rate comparisons leave out groups with too few order lines to give a reliable rate.
- **Insights and recommendations**: fixed rules in [backend/app/services/insight_service.py](backend/app/services/insight_service.py). A recommendation is produced only when its threshold is met for the current selection, and it lists the figures behind it.

## Tests and checks

```bash
cd backend
pytest
```

There are 73 test cases in four groups:

- **Calculation tests** run the analysis on a tiny hand-made dataset whose correct answers can be worked out on paper (record classification, revenue, returns, cancellation rates, product ranking, regions, channels, filters).
- **API tests** call every endpoint against the sample data, check validation errors and empty selections, and compare the headline numbers with [reports/key_metrics.csv](reports/key_metrics.csv), which the notebook writes independently. They also check that the Hindi insights contain the same numbers as the English ones and that every insight sentence has a Hindi version.
- **Dataset tests** check column detection on two different file layouts, separator detection, refund rows, the rule for missing return data, and the upload flow: a small hand-made shop file is uploaded and every figure is checked by hand, wrong mappings are rejected without touching the current data, and the sample can be restored.

- **Connector tests** run the Shopify, WooCommerce and any-URL connectors against simulated stores (no network is used) and check the resulting figures by hand: paging, discounts, refunds, cancelled and test orders, nested JSON, wrong keys, rate limits, refused local addresses, sync, a failed sync keeping the old data, and that the key is stored privately and never returned.

The tests work in temporary folders, so running them never changes the dataset you have loaded.

The frontend is checked with `npm run build`, which runs the TypeScript compiler before bundling.

## Limitations

- Sample data: returns for Amazon-fulfilled orders are not in the file (see above), it covers only three months, so a trend cannot be separated from seasonality, and it has no customer ID.
- There is no customer analysis for any file (repeat purchases, customer value, retention), and no cost data is used, so everything is revenue, not profit.
- Column detection is a suggestion based on names and values. It must be checked on the mapping screen, especially for files with unusual column names.
- The Shopify and WooCommerce connectors have not been run against live stores (see [Connecting a store or website](#connecting-a-store-or-website)). A sync fetches every order again; there is no incremental update and no database, which suits small and medium stores.
- One dataset is active at a time and uploading replaces it. An upload is read fully into memory; files up to about half a million rows were tested.
- The Jupyter notebook is a case study of the sample dataset and is not regenerated for an uploaded file.
- The service keeps the data in memory and has no authentication, including on the upload and store-connection endpoints, and a connected store's key is stored unencrypted on the server. That suits a dataset of this size and a portfolio setting; a larger or multi-user deployment would need a database and access control.
