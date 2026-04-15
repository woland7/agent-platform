const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000";

export type FlightSearchRequest = {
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

export type ParsedFlightSearchRequest = {
  origins: string[];
  destination: string;
  departure_date: string;
  return_date: string | null;
  adults: number;
  max_stops: number | null;
};

export type FlightSummary = {
  overview: string;
  highlights: string[];
};

export type FlightSegment = {
  origin: string | null;
  destination: string | null;
  departure: string | null;
  arrival: string | null;
  carrier: string | null;
  flight_number: string | null;
  duration_minutes: number;
};

export type FlightItinerary = {
  duration_minutes: number;
  segments: FlightSegment[];
};

export type RankedFlightOffer = {
  price_total: number;
  price_currency: string;
  itineraries: FlightItinerary[];
  total_stops: number;
  outbound_stops: number;
  inbound_stops: number;
  ranking_duration: number;
  ranking_stops: number;
  ranking_price: number;
  ranking_outbound_preference: number;
  ranking_inbound_preference: number;
  main_airline: string;
  outbound_time_range: string;
  inbound_time_range: string;
  outbound_summary: string;
  inbound_summary: string;
  stops_display: string;
};

export type FlightSearchResult = {
  job_id: string;
  query: string;
  parsed_request: ParsedFlightSearchRequest;
  offers: RankedFlightOffer[];
  offer_count: number;
  summary: FlightSummary;
  generated_at: string;
};

export async function triggerFlightsRun(request: FlightSearchRequest): Promise<{ job_id: string; status: string; app_name: string }> {
  const response = await fetch(`${API_BASE_URL}/api/flights/runs`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(request),
  });
  if (!response.ok) {
    throw new Error("Failed to trigger flights search");
  }
  return response.json();
}

export async function fetchFlightResult(jobId: string): Promise<FlightSearchResult> {
  const response = await fetch(`${API_BASE_URL}/api/flights/results/${jobId}`);
  if (!response.ok) {
    throw new Error("Failed to load flight search result");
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
