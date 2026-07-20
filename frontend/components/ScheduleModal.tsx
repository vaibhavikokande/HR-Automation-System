"use client";

import { useEffect, useState } from "react";
import { api, AppUser, SuggestedSlot } from "@/lib/api";

interface ScheduleModalProps {
  jobId: string;
  candidateId: string;
  candidateName: string;
  onClose: () => void;
  onBooked: () => void;
}

export default function ScheduleModal({ jobId, candidateId, candidateName, onClose, onBooked }: ScheduleModalProps) {
  const [interviewers, setInterviewers] = useState<AppUser[]>([]);
  const [interviewerId, setInterviewerId] = useState("");
  const [durationMinutes, setDurationMinutes] = useState(30);
  const [windowStart, setWindowStart] = useState("");
  const [windowEnd, setWindowEnd] = useState("");
  const [suggestions, setSuggestions] = useState<SuggestedSlot[] | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api
      .listInterviewers()
      .then((list) => {
        setInterviewers(list);
        if (list.length > 0) setInterviewerId(list[0].id);
      })
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load interviewers"));
  }, []);

  async function handleFindSlots() {
    if (!interviewerId || !windowStart || !windowEnd) {
      setError("Pick an interviewer and an availability window first.");
      return;
    }
    setLoading(true);
    setError(null);
    setSuggestions(null);
    try {
      const slots = await api.suggestInterviewSlots(jobId, candidateId, {
        interviewer_id: interviewerId,
        duration_minutes: durationMinutes,
        candidate_windows: [{ start: new Date(windowStart).toISOString(), end: new Date(windowEnd).toISOString() }],
      });
      setSuggestions(slots);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to fetch suggested slots");
    } finally {
      setLoading(false);
    }
  }

  async function handleBook(slot: SuggestedSlot) {
    setLoading(true);
    setError(null);
    try {
      await api.bookInterviewSlot(jobId, candidateId, {
        interviewer_id: interviewerId,
        start_time: slot.start,
        end_time: slot.end,
      });
      onBooked();
      onClose();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to book interview slot");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4">
      <div className="w-full max-w-md rounded-lg bg-white p-6 shadow-lg">
        <div className="mb-4 flex items-center justify-between">
          <h2 className="text-lg font-semibold">Schedule Interview — {candidateName}</h2>
          <button onClick={onClose} className="text-gray-400 hover:text-gray-600">
            &times;
          </button>
        </div>

        <div className="space-y-3">
          <div>
            <label className="block text-xs font-medium text-gray-600">Interviewer</label>
            <select
              value={interviewerId}
              onChange={(e) => setInterviewerId(e.target.value)}
              className="mt-1 w-full rounded border px-3 py-2 text-sm"
            >
              {interviewers.length === 0 && <option value="">No interviewers found</option>}
              {interviewers.map((iv) => (
                <option key={iv.id} value={iv.id}>
                  {iv.full_name}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="block text-xs font-medium text-gray-600">Duration (minutes)</label>
            <input
              type="number"
              min={15}
              step={15}
              value={durationMinutes}
              onChange={(e) => setDurationMinutes(Number(e.target.value))}
              className="mt-1 w-full rounded border px-3 py-2 text-sm"
            />
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-medium text-gray-600">Candidate available from</label>
              <input
                type="datetime-local"
                value={windowStart}
                onChange={(e) => setWindowStart(e.target.value)}
                className="mt-1 w-full rounded border px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-gray-600">until</label>
              <input
                type="datetime-local"
                value={windowEnd}
                onChange={(e) => setWindowEnd(e.target.value)}
                className="mt-1 w-full rounded border px-3 py-2 text-sm"
              />
            </div>
          </div>

          {error && <p className="text-sm text-red-600">{error}</p>}

          <button
            onClick={handleFindSlots}
            disabled={loading}
            className="w-full rounded bg-indigo-600 py-2 text-sm font-medium text-white hover:bg-indigo-700 disabled:opacity-50"
          >
            {loading ? "Working…" : "Find Available Slots"}
          </button>

          {suggestions && (
            <div className="space-y-2">
              {suggestions.length === 0 && (
                <p className="text-sm text-gray-500">No free slots in that window for both calendars.</p>
              )}
              {suggestions.map((slot) => (
                <button
                  key={slot.start}
                  onClick={() => handleBook(slot)}
                  disabled={loading}
                  className="w-full rounded border border-indigo-600 px-3 py-2 text-left text-sm text-indigo-700 hover:bg-indigo-50 disabled:opacity-50"
                >
                  {new Date(slot.start).toLocaleString()} – {new Date(slot.end).toLocaleTimeString()}
                </button>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
