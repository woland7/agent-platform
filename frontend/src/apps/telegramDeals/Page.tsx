import { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";

import { fetchJobStatus, fetchTelegramDealsResults, triggerTelegramDealsRun } from "./api";

export function TelegramDealsPage() {
  const [latestJobId, setLatestJobId] = useState<string | null>(null);
  const queryClient = useQueryClient();
  const resultsQuery = useQuery({
    queryKey: ["telegram-deals", "results"],
    queryFn: fetchTelegramDealsResults,
    refetchInterval: 15000,
  });
  const jobQuery = useQuery({
    queryKey: ["jobs", latestJobId],
    queryFn: () => fetchJobStatus(latestJobId!),
    enabled: latestJobId !== null,
    refetchInterval: (query) => {
      const status = query.state.data?.status;
      return status === "queued" || status === "running" ? 2000 : false;
    },
  });

  async function handleTriggerRun() {
    const job = await triggerTelegramDealsRun();
    setLatestJobId(job.job_id);
    await queryClient.invalidateQueries({ queryKey: ["telegram-deals", "results"] });
  }

  const results = resultsQuery.data;

  return (
    <section className="grid gap-5 rounded-[2rem] border border-ink/10 bg-white/80 p-6 shadow-[0_20px_60px_rgba(31,41,51,0.08)] backdrop-blur">
      <div className="flex flex-col gap-3 md:flex-row md:items-end md:justify-between">
        <div className="grid gap-2">
          <p className="text-sm uppercase tracking-[0.2em] text-ink/50">telegramDeals</p>
          <h2 className="text-3xl font-semibold">Telegram Deals</h2>
          <p className="max-w-2xl text-ink/70">
            Placeholder frontend page backed by the platform API. It can trigger worker jobs and display the latest accepted deals payload.
          </p>
        </div>
        <button
          className="rounded-full bg-[#d06b3f] px-5 py-3 text-sm font-semibold text-white transition hover:bg-[#b95a31]"
          onClick={handleTriggerRun}
          type="button"
        >
          Run Telegram Scan
        </button>
      </div>

      <div className="rounded-3xl bg-[#f6efe5] p-4 text-sm text-ink/70">
        Last update: {results?.generated_at ? new Date(results.generated_at).toLocaleString() : "no results yet"}
        {" · "}
        Matches: {results?.matched_count ?? 0}
        {jobQuery.data ? (
          <>
            {" · "}
            Job {jobQuery.data.job_id.slice(0, 8)}: {jobQuery.data.status}
          </>
        ) : null}
      </div>

      <div className="grid gap-4">
        {resultsQuery.isLoading ? (
          <div className="rounded-3xl border border-dashed border-ink/20 p-5 text-ink/60">Loading Telegram deals state.</div>
        ) : null}

        {!resultsQuery.isLoading && (!results || results.matches.length === 0) ? (
          <div className="rounded-3xl border border-dashed border-ink/20 p-5 text-ink/60">
            No accepted Telegram deals are stored yet. The backend and worker wiring is in place; richer UI can build on this page later.
          </div>
        ) : null}

        {results?.matches.map((match) => (
          <article key={`${match.message_index}-${match.product_name}`} className="grid gap-3 rounded-3xl border border-ink/10 bg-white p-5">
            <div className="flex flex-col gap-2 md:flex-row md:items-start md:justify-between">
              <div>
                <h3 className="text-xl font-semibold">{match.product_name}</h3>
                <p className="text-sm text-ink/60">{match.category}</p>
              </div>
              <div className="rounded-full bg-[#f1dccb] px-4 py-2 text-sm font-semibold text-[#8d4d2a]">
                {(match.confidence * 100).toFixed(0)}% relevance
              </div>
            </div>
            <div className="flex flex-wrap gap-2 text-sm">
              <span className="rounded-full bg-[#f6efe5] px-3 py-2">{match.discount_percent}% off</span>
              <span className="rounded-full bg-[#f6efe5] px-3 py-2">{match.price ?? "Price n/a"}</span>
            </div>
            <a className="text-sm font-medium text-[#0f6ab8]" href={match.link ?? "#"} rel="noreferrer" target="_blank">
              {match.link ?? "No link captured"}
            </a>
          </article>
        ))}
      </div>
    </section>
  );
}
