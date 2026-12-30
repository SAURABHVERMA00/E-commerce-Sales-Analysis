/** Filter values chosen in the top bar. `null` means "no restriction". */
export interface FilterState {
  startDate: string | null;
  endDate: string | null;
  region: string | null;
}

/** Query-string form of the filters, as the API expects them. */
export interface FilterParams {
  start_date?: string;
  end_date?: string;
  region?: string;
}
