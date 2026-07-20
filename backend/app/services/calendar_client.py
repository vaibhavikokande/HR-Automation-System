from datetime import datetime

from google.oauth2 import service_account
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_exponential

from app.core.config import get_settings
from app.core.exceptions import ExternalServiceError
from app.core.logging import get_logger

logger = get_logger(__name__)

_SCOPES = ["https://www.googleapis.com/auth/calendar"]


class GoogleCalendarClient:
    """Wraps the Google Calendar API using a domain-wide-delegated service
    account: each HR/interviewer's own calendar is accessed by impersonating
    their work email, so no per-user OAuth consent flow is needed for an
    internal HR tool. Requires the Google Workspace admin to grant the
    service account domain-wide delegation for the calendar scope above.
    """

    def __init__(self) -> None:
        settings = get_settings()
        self._credentials_path = settings.GOOGLE_CALENDAR_CREDENTIALS_JSON
        self._base_credentials = (
            service_account.Credentials.from_service_account_file(self._credentials_path, scopes=_SCOPES)
            if self._credentials_path
            else None
        )

    def _service_for(self, user_email: str):
        if self._base_credentials is None:
            raise ExternalServiceError("Google Calendar is not configured (GOOGLE_CALENDAR_CREDENTIALS_JSON missing)")
        delegated = self._base_credentials.with_subject(user_email)
        return build("calendar", "v3", credentials=delegated, cache_discovery=False)

    @retry(
        retry=retry_if_exception_type(HttpError),
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        reraise=True,
    )
    def get_busy_periods(
        self, calendar_emails: list[str], time_min: datetime, time_max: datetime
    ) -> dict[str, list[tuple[datetime, datetime]]]:
        results: dict[str, list[tuple[datetime, datetime]]] = {}
        for email in calendar_emails:
            try:
                service = self._service_for(email)
                body = {
                    "timeMin": time_min.isoformat(),
                    "timeMax": time_max.isoformat(),
                    "items": [{"id": email}],
                }
                response = service.freebusy().query(body=body).execute()
                busy = response["calendars"][email]["busy"]
                results[email] = [
                    (datetime.fromisoformat(b["start"]), datetime.fromisoformat(b["end"])) for b in busy
                ]
            except HttpError:
                raise
            except Exception as exc:  # noqa: BLE001 - surface as a consistent upstream error
                logger.error("calendar_freebusy_failed", email=email, error=str(exc))
                raise ExternalServiceError("Failed to read calendar availability") from exc
        return results

    @retry(
        retry=retry_if_exception_type(HttpError),
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        reraise=True,
    )
    def create_event(
        self,
        organizer_email: str,
        attendee_emails: list[str],
        title: str,
        start: datetime,
        end: datetime,
        description: str = "",
    ) -> str:
        service = self._service_for(organizer_email)
        event = {
            "summary": title,
            "description": description,
            "start": {"dateTime": start.isoformat()},
            "end": {"dateTime": end.isoformat()},
            "attendees": [{"email": email} for email in attendee_emails],
        }
        try:
            created = service.events().insert(calendarId="primary", body=event, sendUpdates="all").execute()
        except HttpError:
            raise
        except Exception as exc:  # noqa: BLE001
            logger.error("calendar_create_event_failed", error=str(exc))
            raise ExternalServiceError("Failed to create calendar event") from exc
        return created["id"]

    def delete_event(self, organizer_email: str, event_id: str) -> None:
        service = self._service_for(organizer_email)
        try:
            service.events().delete(calendarId="primary", eventId=event_id, sendUpdates="all").execute()
        except HttpError as exc:
            if exc.resp.status == 410:  # already deleted/gone
                return
            raise


_calendar_client: GoogleCalendarClient | None = None


def get_calendar_client() -> GoogleCalendarClient:
    global _calendar_client
    if _calendar_client is None:
        _calendar_client = GoogleCalendarClient()
    return _calendar_client
