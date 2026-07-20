from pydantic import BaseModel


class LabeledCount(BaseModel):
    label: str
    count: int


class TimeToHireStats(BaseModel):
    average_days: float | None
    sample_size: int


class RecruiterProductivity(BaseModel):
    recruiter_name: str
    actions: int


class AnalyticsOverview(BaseModel):
    skills_distribution: list[LabeledCount]
    location_distribution: list[LabeledCount]
    experience_distribution: list[LabeledCount]
    match_score_histogram: list[LabeledCount]
    time_to_hire: TimeToHireStats
    recruiter_productivity: list[RecruiterProductivity]
