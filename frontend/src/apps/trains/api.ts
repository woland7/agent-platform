const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000";

export type TrainSearchRequest = {
  query: string;
};

export type JobStatus = {
  job_id: string;
  app_name: string;
  status: string;
  trigger: string;
  created_at: string;
  updated_at: string;
  error: string | null;
  matched_count: number | null;
  result_id: number | null;
};

export type ParsedTrainSearchRequest = {
  origin: string;
  destination: string;
  departure_date: string;
  departure_time: string | null;
  adults: number;
  direct_only: boolean;
};

export type TrainSummary = {
  overview: string;
  highlights: string[];
};

export type TrainSegment = {
  origin: string;
  destination: string;
  departure: string;
  arrival: string;
  train_category: string | null;
  train_number: string | null;
  duration_minutes: number;
};

export type RankedTrainOffer = {
  provider: string;
  provider_solution_id: string;
  origin: string;
  destination: string;
  departure_time: string;
  arrival_time: string;
  duration_minutes: number;
  price_total: number;
  price_currency: string;
  change_count: number;
  train_categories: string[];
  segments: TrainSegment[];
  ranking_price: number;
  ranking_duration: number;
  ranking_changes: number;
  main_operator: string;
  departure_clock: string;
  arrival_clock: string;
  duration_display: string;
  change_label: string;
  summary: string;
};

export type TrainSearchResult = {
  version: string;
  job_id: string;
  query: string;
  parsed_request: ParsedTrainSearchRequest;
  offers: RankedTrainOffer[];
  offer_count: number;
  summary: TrainSummary;
  generated_at: string;
};

export async function triggerTrainsRun(request: TrainSearchRequest): Promise<{ job_id: string; status: string; app_name: string }> {
  const response = await fetch(`${API_BASE_URL}/api/trains/runs`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(request),
  });
  if (!response.ok) {
    throw new Error("Failed to trigger train search");
  }
  return response.json();
}

export async function fetchTrainResult(jobId: string): Promise<TrainSearchResult> {
  const response = await fetch(`${API_BASE_URL}/api/trains/results/${jobId}`);
  if (!response.ok) {
    throw new Error("Failed to load train search result");
  }
  return response.json();
}

export async function fetchJobStatus(jobId: string): Promise<JobStatus> {
  const response = await fetch(`${API_BASE_URL}/api/jobs/${jobId}`);
  if (!response.ok) {
    throw new Error("Failed to load job status");
  }
  return response.json();
}
