import uuid
from datetime import datetime, timedelta

from app.db.models.interview_slot import InterviewSlot, InterviewSlotStatus
from app.db.models.pipeline_status import PipelineStage, PipelineStatus
from app.db.models.user import User
from app.services.calendar_client import GoogleCalendarClient, get_calendar_client

_MAX_SUGGESTIONS = 10


def compute_free_slots(
    busy_periods: list[tuple[datetime, datetime]],
    candidate_windows: list[tuple[datetime, datetime]],
    duration: timedelta,
) -> list[tuple[datetime, datetime]]:
    """Return non-overlapping duration-sized slots inside the candidate's
    availability windows that don't collide with any busy period.

    Slots are proposed at fixed `duration`-sized steps from each window's
    start, so results never overlap each other.
    """
    free: list[tuple[datetime, datetime]] = []
    for window_start, window_end in candidate_windows:
        cursor = window_start
        while cursor + duration <= window_end:
            slot_end = cursor + duration
            if not any(busy_start < slot_end and busy_end > cursor for busy_start, busy_end in busy_periods):
                free.append((cursor, slot_end))
            cursor += duration
    return free


class SchedulingService:
    def __init__(self, calendar_client: GoogleCalendarClient | None = None) -> None:
        self._calendar = calendar_client or get_calendar_client()

    def suggest_slots(
        self,
        hr_email: str,
        interviewer_email: str,
        candidate_windows: list[tuple[datetime, datetime]],
        duration_minutes: int,
    ) -> list[tuple[datetime, datetime]]:
        if not candidate_windows:
            return []

        duration = timedelta(minutes=duration_minutes)
        window_start = min(w[0] for w in candidate_windows)
        window_end = max(w[1] for w in candidate_windows)

        busy_by_calendar = self._calendar.get_busy_periods([hr_email, interviewer_email], window_start, window_end)
        combined_busy = [period for periods in busy_by_calendar.values() for period in periods]

        return compute_free_slots(combined_busy, candidate_windows, duration)[:_MAX_SUGGESTIONS]

    def book_slot(
        self,
        db,
        job_id: uuid.UUID,
        candidate_id: uuid.UUID,
        interviewer: User,
        hr_user: User,
        candidate_email: str | None,
        start: datetime,
        end: datetime,
        job_title: str,
    ) -> InterviewSlot:
        attendees = [interviewer.email] + ([candidate_email] if candidate_email else [])
        event_id = self._calendar.create_event(
            organizer_email=hr_user.email,
            attendee_emails=attendees,
            title=f"Interview: {job_title}",
            start=start,
            end=end,
        )

        slot = InterviewSlot(
            candidate_id=candidate_id,
            job_id=job_id,
            interviewer_id=interviewer.id,
            start_time=start,
            end_time=end,
            calendar_event_id=event_id,
            status=InterviewSlotStatus.CONFIRMED,
        )
        db.add(slot)
        db.add(
            PipelineStatus(
                candidate_id=candidate_id,
                job_id=job_id,
                status=PipelineStage.INTERVIEW_SCHEDULED,
                updated_by=hr_user.id,
            )
        )
        db.flush()
        return slot
