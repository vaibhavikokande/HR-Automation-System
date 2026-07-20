from pydantic import BaseModel


class DashboardStats(BaseModel):
    applications_received_today: int
    resumes_downloaded_today: int
    pending_screening: int
    shortlisted_today: int
    rejected_today: int
    interviews_today: int
    offers_sent_today: int
    joiners_this_week: int
