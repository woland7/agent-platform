import { NavLink, Navigate, Route, Routes } from "react-router-dom";

import { FlightsPage } from "./apps/flights/Page";
import { TelegramDealsPage } from "./apps/telegramDeals/Page";
import { TrainsPage } from "./apps/trains/Page";

export default function App() {
  return (
    <main className="min-h-screen bg-canvas text-ink">
      <section className="mx-auto flex min-h-screen max-w-6xl flex-col gap-8 px-6 py-10">
        <header className="grid gap-3 border-b border-ink/10 pb-6">
          <p className="text-sm uppercase tracking-[0.3em] text-ink/50">Agent Platform</p>
          <h1 className="max-w-3xl text-5xl font-semibold leading-tight">
            Shared platform shell for mini-apps, with Telegram Deals, Flights, and Trains running on the same backend boundary.
          </h1>
          <p className="max-w-2xl text-lg text-ink/70">
            FastAPI owns orchestration, the worker runs jobs, and mini-apps live behind consistent API and UI boundaries.
          </p>
        </header>
        <nav className="flex flex-wrap gap-3">
          <AppNavLink to="/">Overview</AppNavLink>
          <AppNavLink to="/telegram-deals">Telegram Deals</AppNavLink>
          <AppNavLink to="/flights">Flights</AppNavLink>
          <AppNavLink to="/trains">Trains</AppNavLink>
        </nav>
        <Routes>
          <Route path="/" element={<OverviewPage />} />
          <Route path="/telegram-deals" element={<TelegramDealsPage />} />
          <Route path="/flights" element={<FlightsPage />} />
          <Route path="/trains" element={<TrainsPage />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </section>
    </main>
  );
}

function AppNavLink({ to, children }: { to: string; children: string }) {
  return (
    <NavLink
      to={to}
      className={({ isActive }) =>
        `rounded-full px-4 py-2 text-sm font-semibold transition ${
          isActive ? "bg-[#1f2933] text-white" : "bg-white/70 text-ink hover:bg-white"
        }`
      }
      end={to === "/"}
    >
      {children}
    </NavLink>
  );
}

function OverviewPage() {
  return (
    <section className="grid gap-5 rounded-[2rem] border border-ink/10 bg-white/80 p-6 shadow-[0_20px_60px_rgba(31,41,51,0.08)] backdrop-blur">
      <div className="grid gap-2">
        <p className="text-sm uppercase tracking-[0.2em] text-ink/50">Frontend Routes</p>
        <h2 className="text-3xl font-semibold">Mini-App Endpoints</h2>
        <p className="max-w-2xl text-ink/70">
          Each mini-app is mounted on its own frontend route via React Router and talks only to backend APIs.
        </p>
      </div>
      <div className="grid gap-4 md:grid-cols-2">
        <article className="rounded-3xl border border-ink/10 bg-[#fbf7f1] p-5">
          <p className="text-sm uppercase tracking-[0.2em] text-ink/50">Route</p>
          <h3 className="mt-2 text-2xl font-semibold">/telegram-deals</h3>
          <p className="mt-2 text-sm text-ink/70">Periodic Telegram scanning, latest accepted matches, and job-backed manual runs.</p>
        </article>
        <article className="rounded-3xl border border-ink/10 bg-[#eef4fb] p-5">
          <p className="text-sm uppercase tracking-[0.2em] text-ink/50">Route</p>
          <h3 className="mt-2 text-2xl font-semibold">/flights</h3>
          <p className="mt-2 text-sm text-ink/70">Request-driven flight search with backend ranking, persisted results, and generic job polling.</p>
        </article>
        <article className="rounded-3xl border border-ink/10 bg-[#eef4fb] p-5">
          <p className="text-sm uppercase tracking-[0.2em] text-ink/50">Route</p>
          <h3 className="mt-2 text-2xl font-semibold">/trains</h3>
          <p className="mt-2 text-sm text-ink/70">Request-driven Trenitalia search with backend ranking, persisted results, and generic job polling.</p>
        </article>
      </div>
    </section>
  );
}
