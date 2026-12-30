import { lazy, Suspense } from "react";

import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";

import { AppLayout } from "./components/layout/AppLayout";
import { Skeleton } from "./components/ui/States";
import { FiltersProvider } from "./hooks/FiltersContext";

// Each page is its own bundle, loaded the first time it is opened.
const Overview = lazy(() => import("./pages/Overview").then((module) => ({ default: module.Overview })));
const Products = lazy(() => import("./pages/Products").then((module) => ({ default: module.Products })));
const Fulfilment = lazy(() => import("./pages/Fulfilment").then((module) => ({ default: module.Fulfilment })));
const Sales = lazy(() => import("./pages/Sales").then((module) => ({ default: module.Sales })));
const DataSource = lazy(() => import("./pages/DataSource").then((module) => ({ default: module.DataSource })));
const Help = lazy(() => import("./pages/Help").then((module) => ({ default: module.Help })));
const Insights = lazy(() => import("./pages/Insights").then((module) => ({ default: module.Insights })));

function PageFallback() {
  return (
    <div className="space-y-6" role="status" aria-label="Loading page">
      <Skeleton className="h-28 w-full rounded-xl" />
      <Skeleton className="h-80 w-full rounded-xl" />
    </div>
  );
}

export default function App() {
  return (
    <BrowserRouter>
      <FiltersProvider>
        <Suspense fallback={<PageFallback />}>
          <Routes>
            <Route element={<AppLayout />}>
              <Route index element={<Overview />} />
              <Route path="products" element={<Products />} />
              <Route path="fulfilment" element={<Fulfilment />} />
              <Route path="sales" element={<Sales />} />
              <Route path="insights" element={<Insights />} />
              <Route path="data" element={<DataSource />} />
              <Route path="help" element={<Help />} />
              <Route path="*" element={<Navigate to="/" replace />} />
            </Route>
          </Routes>
        </Suspense>
      </FiltersProvider>
    </BrowserRouter>
  );
}
