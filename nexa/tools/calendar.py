import datetime
import json

from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from langchain_core.tools import tool

from nexa.auth.google_oauth import get_google_credentials

CALENDAR_SCOPES = ["https://www.googleapis.com/auth/calendar"]


@tool
def check_calendar(query: str) -> str:
    """Check the user's Google Calendar for upcoming events.

    Returns the next 10 upcoming events with their start times and summaries.
    """
    creds = get_google_credentials(CALENDAR_SCOPES, token_path="token.json")

    try:
        service = build("calendar", "v3", credentials=creds)
        now = datetime.datetime.now(tz=datetime.timezone.utc).isoformat()

        events_result = (
            service.events()
            .list(
                calendarId="primary",
                timeMin=now,
                maxResults=10,
                singleEvents=True,
                orderBy="startTime",
            )
            .execute()
        )
        events = events_result.get("items", [])

        if not events:
            return "No upcoming events found."

        result = []
        for event in events:
            start = event["start"].get("dateTime", event["start"].get("date"))
            result.append({"start": start, "summary": event.get("summary", "(No title)")})

        return json.dumps(result, indent=2)

    except HttpError as error:
        return f"Calendar API error: {error}"


@tool
def add_event_to_calendar(
    summary: str,
    start_time: str,
    end_time: str,
    description: str = "",
    location: str = "",
    timezone: str = "UTC",
    recurrence: str = "",
) -> str:
    """Add an event to the user's Google Calendar.

    Args:
        summary: Title of the event.
        start_time: Start date/time in ISO format (e.g. 2025-05-05T09:30:00).
        end_time: End date/time in ISO format.
        description: Optional event description.
        location: Optional event location.
        timezone: Timezone (e.g. Asia/Kolkata, UTC). Defaults to UTC.
        recurrence: Optional recurrence rule (e.g. DAILY, WEEKLY, MONTHLY).
    """
    creds = get_google_credentials(CALENDAR_SCOPES, token_path="token.json")

    try:
        service = build("calendar", "v3", credentials=creds)

        event_body = {
            "summary": summary,
            "description": description,
            "location": location,
            "start": {"dateTime": start_time, "timeZone": timezone},
            "end": {"dateTime": end_time, "timeZone": timezone},
        }

        if recurrence:
            event_body["recurrence"] = [f"RRULE:FREQ={recurrence}"]

        event = service.events().insert(calendarId="primary", body=event_body).execute()
        return f"Event created: {event.get('summary')} on {event['start'].get('dateTime', event['start'].get('date'))}"

    except HttpError as error:
        return f"Calendar API error: {error}"
