"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { api, JobDescription } from "@/lib/api";

export default function JobsPage() {
  const [jobs, setJobs] = useState<JobDescription[]>([]);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function refresh() {
    try {
      setJobs(await api.listJobs());
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load jobs");
    }
  }

  useEffect(() => {
    refresh();
  }, []);

  async function handleUpload(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (!file) return;
    setUploading(true);
    setError(null);
    try {
      await api.uploadJobDescription(file);
      await refresh();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Upload failed");
    } finally {
      setUploading(false);
      e.target.value = "";
    }
  }

  return (
    <div className="mx-auto max-w-4xl p-8">
      <div className="mb-6 flex items-center justify-between">
        <h1 className="text-2xl font-semibold">Job Descriptions</h1>
        <label className="cursor-pointer rounded bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-700">
          {uploading ? "Uploading..." : "Upload JD"}
          <input type="file" accept=".pdf,.docx,.txt" onChange={handleUpload} className="hidden" disabled={uploading} />
        </label>
      </div>

      {error && <p className="mb-4 text-sm text-red-600">{error}</p>}

      <div className="space-y-3">
        {jobs.map((job) => (
          <Link
            key={job.id}
            href={`/jobs/${job.id}`}
            className="block rounded-lg border bg-white p-4 shadow-sm hover:shadow"
          >
            <div className="flex items-center justify-between">
              <h2 className="font-medium">{job.title}</h2>
              <span className="text-xs text-gray-500">
                {new Date(job.created_at).toLocaleDateString()}
              </span>
            </div>
            <p className="mt-1 text-sm text-gray-600">
              {job.required_skills.slice(0, 6).join(", ")}
              {job.required_skills.length > 6 ? "…" : ""}
            </p>
            <p className="mt-1 text-xs text-gray-500">
              {job.location ?? "Any location"} · {job.experience_min ?? "-"}-{job.experience_max ?? "-"} yrs
            </p>
          </Link>
        ))}
        {jobs.length === 0 && <p className="text-sm text-gray-500">No job descriptions yet. Upload one to get started.</p>}
      </div>
    </div>
  );
}
