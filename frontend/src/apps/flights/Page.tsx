import { useState } from "react";
import { useQuery } from "@tanstack/react-query";

import { fetchFlightResult, fetchJobStatus, triggerFlightsRun } from "./api";

const DEFAULT_QUERY = "Find me the best round-trip flights from Zurich to Lisbon leaving May 10 and coming back May 14 with at most 1 stop.";

export function FlightsPage() {
  const [query, setQuery] = useState(DEFAULT_QUERY);
  const [latestJobId, setLatestJobId] = useState<string | null>(null);

  const jobQuery = useQuery({
    queryKey: ["jobs", latestJobId],
    queryFn: () => fetchJobStatus(latestJobId!),
    enabled: latestJobId !== null,
    refetchInterval: (currentQuery) => {
      const status = currentQuery.state.data?.status;
      return status === "queued" || status === "running" ? 2000 : false;
    },
  });

  const resultQuery = useQuery({
    queryKey: ["flights", "results", latestJobId],
    queryFn: () => fetchFlightResult(latestJobId!),
    enabled: latestJobId !== null && jobQuery.data?.status === "completed",
  });

  async function handleSearch() {
    const response = await triggerFlightsRun({ query });
    setLatestJobId(response.job_id);
  }

  return (
    <section className="grid gap-5 rounded-[2rem] border border-ink/10 bg-white/80 p-6 shadow-[0_20px_60px_rgba(31,41,51,0.08)] backdrop-blur">
      <div className="grid gap-2">
        <p className="text-sm uppercase tracking-[0.2em] text-ink/50">flights</p>
        <h2 className="text-3xl font-semibold">Flights</h2>
        <p className="max-w-2xl text-ink/70">
          Request-driven flight search running through the platform job boundary, with provider normalization and ranked results persisted by the backend.
        </p>
      </div>

      <label className="grid gap-2">
        <span className="text-sm font-medium text-ink/70">Search query</span>
        <textarea
          className="min-h-28 rounded-3xl border border-ink/10 bg-[#fbf7f1] px-4 py-3 text-sm outline-none"
          value={query}
          onChange={(event) => setQuery(event.target.value)}
        />
      </label>

      <div className="flex flex-wrap items-center gap-3">
        <button
          className="rounded-full bg-[#0f6ab8] px-5 py-3 text-sm font-semibold text-white transition hover:bg-[#0c588f]"
          onClick={handleSearch}
          type="button"
        >
          Search Flights
        </button>
        <div className="rounded-full bg-[#eef4fb] px-4 py-2 text-sm text-ink/70">
          {jobQuery.data ? `Job ${jobQuery.data.job_id.slice(0, 8)}: ${jobQuery.data.status}` : "No flight search job yet"}
        </div>
      </div>

      {jobQuery.data?.error ? (
        <div className="rounded-3xl border border-[#d06b3f]/20 bg-[#fdf2eb] p-4 text-sm text-[#8d4d2a]">{jobQuery.data.error}</div>
      ) : null}

      {resultQuery.data ? (
        <div className="grid gap-4">
          <div className="rounded-3xl bg-[#eef4fb] p-4 text-sm text-ink/80">
            <p className="font-semibold">{resultQuery.data.summary.overview}</p>
            <p className="mt-2">
              {resultQuery.data.parsed_request.origins.join(", ")} to {resultQuery.data.parsed_request.destination} · {resultQuery.data.offer_count} ranked options
            </p>
            {resultQuery.data.summary.highlights.length > 0 ? (
              <ul className="mt-3 grid gap-1">
                {resultQuery.data.summary.highlights.map((highlight) => (
                  <li key={highlight}>• {highlight}</li>
                ))}
              </ul>
            ) : null}
          </div>

          <div className="grid gap-3">
            {resultQuery.data.offers.map((offer, index) => (
              <article key={`${offer.main_airline}-${offer.outbound_summary}-${offer.price_total}`} className="grid gap-3 rounded-3xl border border-ink/10 bg-white p-5">
                <div className="flex flex-col gap-2 md:flex-row md:items-start md:justify-between">
                  <div>
                    <h3 className="text-xl font-semibold">
                      #{index + 1} · {offer.price_total} {offer.price_currency}
                    </h3>
                    <p className="text-sm text-ink/60">{offer.main_airline}</p>
                  </div>
                  <div className="rounded-full bg-[#f6efe5] px-4 py-2 text-sm font-semibold text-[#8d4d2a]">{offer.stops_display} stop(s)</div>
                </div>
                <div className="grid gap-2 text-sm text-ink/75 md:grid-cols-3">
                  <div>Outbound: {offer.outbound_summary}</div>
                  <div>Inbound: {offer.inbound_summary}</div>
                  <div>Total duration: {Math.round(offer.ranking_duration)} min</div>
                </div>
              </article>
            ))}
          </div>
        </div>
      ) : null}

      {latestJobId !== null && jobQuery.data?.status === "completed" && !resultQuery.data ? (
        <div className="rounded-3xl border border-dashed border-ink/20 p-5 text-ink/60">Loading persisted flight results.</div>
      ) : null}
    </section>
  );
}
