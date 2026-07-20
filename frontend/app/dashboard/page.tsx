"use client";

import { useEffect, useState } from "react";
import { api, DashboardStats } from "@/lib/api";

const CARDS: { key: keyof DashboardStats; label: string }[] = [
  { key: "applications_received_today", label: "Applications Received Today" },
  { key: "resumes_downloaded_today", label: "Resumes Downloaded Today" },
  { key: "pending_screening", label: "Pending Screening" },
  { key: "shortlisted_today", label: "Shortlisted Today" },
  { key: "rejected_today", label: "Rejected Today" },
  { key: "interviews_today", label: "Interviews Today" },
  { key: "offers_sent_today", label: "Offers Sent Today" },
  { key: "joiners_this_week", label: "Joiners This Week" },
];

export default function DashboardPage() {
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api
      .getDashboard()
      .then(setStats)
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load dashboard"));
  }, []);

  return (
    <div className="mx-auto max-w-5xl p-8">
      <h1 className="mb-6 text-2xl font-semibold">Today&apos;s Hiring Activity</h1>

      {error && <p className="mb-4 text-sm text-red-600">{error}</p>}

      {!stats && !error && <p className="text-sm text-gray-500">Loading…</p>}

      {stats && (
        <div className="grid grid-cols-2 gap-4 sm:grid-cols-4">
          {CARDS.map((card) => (
            <div key={card.key} className="rounded-lg border bg-white p-4 shadow-sm">
              <p className="text-2xl font-semibold">{stats[card.key]}</p>
              <p className="mt-1 text-xs text-gray-500">{card.label}</p>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
