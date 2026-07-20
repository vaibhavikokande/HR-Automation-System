"use client";

import { useEffect, useState } from "react";
import BarChart from "@/components/BarChart";
import { api, AnalyticsOverview } from "@/lib/api";

function Panel({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <div className="rounded-lg border bg-white p-5 shadow-sm">
      <h2 className="mb-4 text-sm font-semibold text-gray-800">{title}</h2>
      {children}
    </div>
  );
}

export default function AnalyticsPage() {
  const [data, setData] = useState<AnalyticsOverview | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api
      .getAnalytics()
      .then(setData)
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load analytics"));
  }, []);

  return (
    <div className="mx-auto max-w-5xl p-8">
      <h1 className="mb-6 text-2xl font-semibold">Recruitment Analytics</h1>

      {error && <p className="mb-4 text-sm text-red-600">{error}</p>}
      {!data && !error && <p className="text-sm text-gray-500">Loading…</p>}

      {data && (
        <div className="grid grid-cols-1 gap-6 sm:grid-cols-2">
          <Panel title="Skills Distribution">
            <BarChart data={data.skills_distribution.map((d) => ({ label: d.label, count: d.count }))} />
          </Panel>

          <Panel title="Candidate Location Distribution">
            <BarChart data={data.location_distribution.map((d) => ({ label: d.label, count: d.count }))} />
          </Panel>

          <Panel title="Experience Distribution">
            <BarChart data={data.experience_distribution.map((d) => ({ label: d.label, count: d.count }))} />
          </Panel>

          <Panel title="Match Score Histogram">
            <BarChart data={data.match_score_histogram.map((d) => ({ label: d.label, count: d.count }))} />
          </Panel>

          <Panel title="Time to Hire">
            {data.time_to_hire.sample_size > 0 ? (
              <div>
                <p className="text-3xl font-semibold">{data.time_to_hire.average_days} days</p>
                <p className="mt-1 text-xs text-gray-500">
                  average across {data.time_to_hire.sample_size} hired candidate
                  {data.time_to_hire.sample_size === 1 ? "" : "s"}
                </p>
              </div>
            ) : (
              <p className="text-sm text-gray-500">No hires recorded yet.</p>
            )}
          </Panel>

          <Panel title="Recruiter Productivity (last 30 days)">
            <BarChart
              data={data.recruiter_productivity.map((d) => ({ label: d.recruiter_name, count: d.actions }))}
              emptyLabel="No pipeline activity in the last 30 days."
            />
          </Panel>
        </div>
      )}
    </div>
  );
}
