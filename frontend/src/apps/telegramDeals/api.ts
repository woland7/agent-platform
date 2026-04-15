const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000";

export type DealMatch = {
  message_index: number;
  product_name: string;
  category: string;
  price: string | null;
  discount_percent: number;
  link: string | null;
  confidence: number;
};

export type TelegramDealsResults = {
  generated_at: string | null;
  matches: DealMatch[];
  matched_count: number;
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

export async function fetchTelegramDealsResults(): Promise<TelegramDealsResults> {
  const response = await fetch(`${API_BASE_URL}/api/telegram-deals/results`);
  if (!response.ok) {
    throw new Error("Failed to load Telegram deals results");
  }
  return response.json();
}

export async function triggerTelegramDealsRun(): Promise<{ job_id: string; status: string }> {
  const response = await fetch(`${API_BASE_URL}/api/telegram-deals/runs`, { method: "POST" });
  if (!response.ok) {
    throw new Error("Failed to trigger Telegram deals run");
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
