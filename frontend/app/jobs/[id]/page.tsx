"use client";

import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import ScheduleModal from "@/components/ScheduleModal";
import { api, AppUser, InterviewSlot, JobDescription, MatchScore, SearchHistoryEntry, getToken } from "@/lib/api";

const PRIORITY_STYLES: Record<MatchScore["priority"], string> = {
  P1: "bg-green-100 text-green-800",
  P2: "bg-yellow-100 text-yellow-800",
  P3: "bg-gray-100 text-gray-700",
};

export default function JobDetailPage() {
  const params = useParams<{ id: string }>();
  const jobId = params.id;

  const [job, setJob] = useState<JobDescription | null>(null);
  const [candidates, setCandidates] = useState<MatchScore[]>([]);
  const [searchHistory, setSearchHistory] = useState<SearchHistoryEntry[]>([]);
  const [interviewSlots, setInterviewSlots] = useState<InterviewSlot[]>([]);
  const [interviewers, setInterviewers] = useState<AppUser[]>([]);
  const [schedulingCandidate, setSchedulingCandidate] = useState<MatchScore | null>(null);
  const [importing, setImporting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function refresh() {
    const [jobData, candidateData, historyData, slotsData, interviewerData] = await Promise.all([
      api.getJob(jobId),
      api.listCandidates(jobId),
      api.listSearchHistory(jobId),
      api.listInterviewSlots(jobId),
      api.listInterviewers(),
    ]);
    setJob(jobData);
    setCandidates(candidateData);
    setSearchHistory(historyData);
    setInterviewSlots(slotsData);
    setInterviewers(interviewerData);
  }

  function candidateName(candidateId: string): string {
    return candidates.find((c) => c.candidate_id === candidateId)?.candidate_name ?? "Unknown candidate";
  }

  function interviewerName(interviewerId: string): string {
    return interviewers.find((iv) => iv.id === interviewerId)?.full_name ?? "Unknown interviewer";
  }

  useEffect(() => {
    refresh().catch((err) => setError(err instanceof Error ? err.message : "Failed to load job"));
  }, [jobId]);

  async function handleImport(e: React.ChangeEvent<HTMLInputElement>) {
    const files = Array.from(e.target.files ?? []);
    if (files.length === 0) return;
    setImporting(true);
    setError(null);
    try {
      await api.importResumes(jobId, files);
      await refresh();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Import failed");
    } finally {
      setImporting(false);
      e.target.value = "";
    }
  }

  async function handleExport() {
    const res = await fetch(api.exportUrl(jobId), {
      headers: { Authorization: `Bearer ${getToken()}` },
    });
    if (!res.ok) {
      setError("Export failed");
      return;
    }
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `${job?.title ?? "candidates"}.xlsx`;
    a.click();
    URL.revokeObjectURL(url);
  }

  if (!job) return <div className="p-8 text-sm text-gray-500">Loading…</div>;

  return (
    <div className="mx-auto max-w-5xl p-8">
      <div className="mb-6 flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-semibold">{job.title}</h1>
          <p className="text-sm text-gray-600">
            {job.location ?? "Any location"} · {job.experience_min ?? "-"}-{job.experience_max ?? "-"} yrs ·{" "}
            notice ≤ {job.notice_period_days ?? "-"}d
          </p>
        </div>
        <div className="flex gap-2">
          <label className="cursor-pointer rounded bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-700">
            {importing ? "Importing..." : "Import Resumes"}
            <input
              type="file"
              accept=".pdf,.docx,.txt"
              multiple
              onChange={handleImport}
              className="hidden"
              disabled={importing}
            />
          </label>
          <button
            onClick={handleExport}
            className="rounded border border-indigo-600 px-4 py-2 text-sm font-medium text-indigo-600 hover:bg-indigo-50"
          >
            Export Excel
          </button>
        </div>
      </div>

      {error && <p className="mb-4 text-sm text-red-600">{error}</p>}

      <table className="w-full overflow-hidden rounded-lg border bg-white text-sm shadow-sm">
        <thead className="bg-gray-100 text-left text-xs uppercase text-gray-500">
          <tr>
            <th className="px-4 py-2">Candidate</th>
            <th className="px-4 py-2">Match %</th>
            <th className="px-4 py-2">Priority</th>
            <th className="px-4 py-2">Rationale</th>
            <th className="px-4 py-2"></th>
          </tr>
        </thead>
        <tbody>
          {candidates.map((c) => (
            <tr key={c.id} className="border-t align-top">
              <td className="px-4 py-3 font-medium">{c.candidate_name}</td>
              <td className="px-4 py-3">{(c.overall_score * 100).toFixed(0)}%</td>
              <td className="px-4 py-3">
                <span className={`rounded-full px-2 py-1 text-xs font-medium ${PRIORITY_STYLES[c.priority]}`}>
                  {c.priority}
                </span>
              </td>
              <td className="px-4 py-3 text-gray-600">{c.rationale}</td>
              <td className="px-4 py-3">
                <button
                  onClick={() => setSchedulingCandidate(c)}
                  className="whitespace-nowrap text-xs font-medium text-indigo-600 hover:text-indigo-800"
                >
                  Schedule
                </button>
              </td>
            </tr>
          ))}
          {candidates.length === 0 && (
            <tr>
              <td colSpan={5} className="px-4 py-6 text-center text-gray-500">
                No candidates yet. Import resumes to run matching.
              </td>
            </tr>
          )}
        </tbody>
      </table>

      {interviewSlots.length > 0 && (
        <div className="mt-8">
          <h2 className="mb-3 text-lg font-semibold">Scheduled Interviews</h2>
          <table className="w-full overflow-hidden rounded-lg border bg-white text-sm shadow-sm">
            <thead className="bg-gray-100 text-left text-xs uppercase text-gray-500">
              <tr>
                <th className="px-4 py-2">Candidate</th>
                <th className="px-4 py-2">Interviewer</th>
                <th className="px-4 py-2">When</th>
                <th className="px-4 py-2">Status</th>
              </tr>
            </thead>
            <tbody>
              {interviewSlots.map((slot) => (
                <tr key={slot.id} className="border-t">
                  <td className="px-4 py-3 font-medium">{candidateName(slot.candidate_id)}</td>
                  <td className="px-4 py-3">{interviewerName(slot.interviewer_id)}</td>
                  <td className="px-4 py-3">{new Date(slot.start_time).toLocaleString()}</td>
                  <td className="px-4 py-3 capitalize">{slot.status}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {schedulingCandidate && (
        <ScheduleModal
          jobId={jobId}
          candidateId={schedulingCandidate.candidate_id}
          candidateName={schedulingCandidate.candidate_name}
          onClose={() => setSchedulingCandidate(null)}
          onBooked={refresh}
        />
      )}

      {searchHistory.length > 0 && (
        <div className="mt-8">
          <h2 className="mb-3 text-lg font-semibold">Search History</h2>
          <table className="w-full overflow-hidden rounded-lg border bg-white text-sm shadow-sm">
            <thead className="bg-gray-100 text-left text-xs uppercase text-gray-500">
              <tr>
                <th className="px-4 py-2">Date</th>
                <th className="px-4 py-2">Query</th>
                <th className="px-4 py-2">Downloaded</th>
                <th className="px-4 py-2">Shortlisted</th>
                <th className="px-4 py-2">Rejected</th>
              </tr>
            </thead>
            <tbody>
              {searchHistory.map((h) => (
                <tr key={h.id} className="border-t">
                  <td className="px-4 py-3">{new Date(h.run_at).toLocaleString()}</td>
                  <td className="px-4 py-3 text-gray-600">{h.query}</td>
                  <td className="px-4 py-3">{h.candidates_downloaded}</td>
                  <td className="px-4 py-3">{h.shortlisted}</td>
                  <td className="px-4 py-3">{h.rejected}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
