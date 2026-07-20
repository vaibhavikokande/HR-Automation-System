const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export function getToken(): string | null {
  if (typeof window === "undefined") return null;
  return localStorage.getItem("access_token");
}

export function setToken(token: string): void {
  localStorage.setItem("access_token", token);
}

export function clearToken(): void {
  localStorage.removeItem("access_token");
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const token = getToken();
  const headers = new Headers(options.headers);
  if (token) headers.set("Authorization", `Bearer ${token}`);
  if (!(options.body instanceof FormData) && options.body) {
    headers.set("Content-Type", "application/json");
  }

  const response = await fetch(`${API_URL}${path}`, { ...options, headers });
  if (!response.ok) {
    const detail = await response.json().catch(() => ({ detail: response.statusText }));
    throw new Error(detail.detail || "Request failed");
  }
  if (response.headers.get("content-type")?.includes("application/json")) {
    return response.json() as Promise<T>;
  }
  return response as unknown as T;
}

export interface JobDescription {
  id: string;
  title: string;
  required_skills: string[];
  preferred_skills: string[];
  experience_min: number | null;
  experience_max: number | null;
  location: string | null;
  education: string | null;
  notice_period_days: number | null;
  keywords: string[];
  created_at: string;
}

export interface MatchScore {
  id: string;
  resume_id: string;
  job_id: string;
  candidate_id: string;
  candidate_name: string;
  skill_match: number;
  experience_match: number;
  education_match: number;
  location_match: number;
  notice_match: number;
  overall_score: number;
  rationale: string;
  priority: "P1" | "P2" | "P3";
}

export interface SearchHistoryEntry {
  id: string;
  job_id: string;
  query: string;
  run_at: string;
  candidates_downloaded: number;
  shortlisted: number;
  rejected: number;
}

export interface DashboardStats {
  applications_received_today: number;
  resumes_downloaded_today: number;
  pending_screening: number;
  shortlisted_today: number;
  rejected_today: number;
  interviews_today: number;
  offers_sent_today: number;
  joiners_this_week: number;
}

export interface LabeledCount {
  label: string;
  count: number;
}

export interface TimeToHireStats {
  average_days: number | null;
  sample_size: number;
}

export interface RecruiterProductivity {
  recruiter_name: string;
  actions: number;
}

export interface AnalyticsOverview {
  skills_distribution: LabeledCount[];
  location_distribution: LabeledCount[];
  experience_distribution: LabeledCount[];
  match_score_histogram: LabeledCount[];
  time_to_hire: TimeToHireStats;
  recruiter_productivity: RecruiterProductivity[];
}

export interface AppUser {
  id: string;
  email: string;
  full_name: string;
  role: "admin" | "hr" | "interviewer";
  is_active: boolean;
}

export interface TimeWindow {
  start: string;
  end: string;
}

export interface SuggestedSlot {
  start: string;
  end: string;
}

export interface InterviewSlot {
  id: string;
  candidate_id: string;
  job_id: string;
  interviewer_id: string;
  start_time: string;
  end_time: string;
  calendar_event_id: string | null;
  status: "proposed" | "confirmed" | "cancelled" | "completed";
}

export const api = {
  login: (email: string, password: string) =>
    request<{ access_token: string; token_type: string }>("/api/v1/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    }),

  listJobs: () => request<JobDescription[]>("/api/v1/job-descriptions"),

  getJob: (id: string) => request<JobDescription>(`/api/v1/job-descriptions/${id}`),

  uploadJobDescription: (file: File) => {
    const form = new FormData();
    form.append("file", file);
    return request<JobDescription>("/api/v1/job-descriptions", { method: "POST", body: form });
  },

  importResumes: (jobId: string, files: File[]) => {
    const form = new FormData();
    files.forEach((f) => form.append("files", f));
    return request<MatchScore[]>(`/api/v1/job-descriptions/${jobId}/resumes`, {
      method: "POST",
      body: form,
    });
  },

  listCandidates: (jobId: string) =>
    request<MatchScore[]>(`/api/v1/job-descriptions/${jobId}/candidates`),

  listSearchHistory: (jobId: string) =>
    request<SearchHistoryEntry[]>(`/api/v1/job-descriptions/${jobId}/search-history`),

  getDashboard: () => request<DashboardStats>("/api/v1/dashboard"),

  getAnalytics: (jobId?: string) =>
    request<AnalyticsOverview>(`/api/v1/analytics${jobId ? `?job_id=${jobId}` : ""}`),

  listInterviewers: () => request<AppUser[]>("/api/v1/users?role=interviewer"),

  suggestInterviewSlots: (
    jobId: string,
    candidateId: string,
    payload: { interviewer_id: string; duration_minutes: number; candidate_windows: TimeWindow[] }
  ) =>
    request<SuggestedSlot[]>(`/api/v1/job-descriptions/${jobId}/candidates/${candidateId}/interview-slots/suggest`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  bookInterviewSlot: (
    jobId: string,
    candidateId: string,
    payload: { interviewer_id: string; start_time: string; end_time: string }
  ) =>
    request<InterviewSlot>(`/api/v1/job-descriptions/${jobId}/candidates/${candidateId}/interview-slots`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  listInterviewSlots: (jobId: string) =>
    request<InterviewSlot[]>(`/api/v1/job-descriptions/${jobId}/interview-slots`),

  exportUrl: (jobId: string) => `${API_URL}/api/v1/job-descriptions/${jobId}/export`,
};
