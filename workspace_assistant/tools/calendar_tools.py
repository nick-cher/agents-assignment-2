"""
Option A: Calendar Assistant Tools

Five tools for Google Calendar. Each one is a plain Python function: ADK reads
the function name, type hints, and docstring to build the schema the LLM sees,
so those three things ARE the tool's public contract. Every tool returns a dict
with a 'status' key and wraps its API call in try/except so failures come back
as data the agent can explain, not crashes.
"""

from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from typing import Optional

from tools.auth import get_calendar_service


# The primary calendar's timezone (e.g. "America/Los_Angeles"). We look it up
# once and cache it so every tool call doesn't hit the API for it again.
_TZ_CACHE: dict[str, str] = {}


def _timezone_name(service) -> str:
    """Return the primary calendar's IANA timezone name, cached after first lookup."""
    if "tz" not in _TZ_CACHE:
        cal = service.calendars().get(calendarId="primary").execute()
        _TZ_CACHE["tz"] = cal.get("timeZone", "UTC")
    return _TZ_CACHE["tz"]


def _to_rfc3339(value: str, tz: ZoneInfo) -> str:
    """Turn an ISO string like '2026-07-06T14:00:00' into a timezone-aware
    RFC3339 timestamp the Calendar API accepts. If the string has no timezone,
    we assume the calendar's own timezone."""
    dt = datetime.fromisoformat(value)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=tz)
    return dt.isoformat()


def list_upcoming_events(
    max_results: int = 10,
    time_min: Optional[str] = None,
    time_max: Optional[str] = None,
) -> dict:
    """List upcoming events on the user's primary calendar.

    Args:
        max_results: Maximum number of events to return (default 10).
        time_min: Optional ISO 8601 start of the window (e.g. '2026-07-06T00:00:00').
            Defaults to right now.
        time_max: Optional ISO 8601 end of the window. Defaults to no upper bound.

    Returns:
        dict with 'status' and either 'events' (list of {id, summary, start, end})
        or an error 'message'.
    """
    try:
        service = get_calendar_service()
        tz = ZoneInfo(_timezone_name(service))
        params = {
            "calendarId": "primary",
            "timeMin": _to_rfc3339(time_min, tz) if time_min else datetime.now(tz).isoformat(),
            "maxResults": max_results,
            "singleEvents": True,
            "orderBy": "startTime",
        }
        if time_max:
            params["timeMax"] = _to_rfc3339(time_max, tz)

        result = service.events().list(**params).execute()
        events = [
            {
                "id": e.get("id"),
                "summary": e.get("summary", "(no title)"),
                "start": e["start"].get("dateTime", e["start"].get("date")),
                "end": e["end"].get("dateTime", e["end"].get("date")),
            }
            for e in result.get("items", [])
        ]
        return {"status": "success", "count": len(events), "events": events}
    except Exception as e:
        return {"status": "error", "message": f"Could not list events: {e}"}


def find_available_slots(
    date: str,
    duration_minutes: int = 60,
    work_start_hour: int = 9,
    work_end_hour: int = 17,
) -> dict:
    """Find free time slots on a given day that can fit a meeting of a given length.

    Walks through the day's existing events between the working hours and returns
    the gaps that are at least `duration_minutes` long.

    Args:
        date: The day to search, as 'YYYY-MM-DD'.
        duration_minutes: Required free block length in minutes (default 60).
        work_start_hour: Start of the working window on a 24-hour clock (default 9).
        work_end_hour: End of the working window on a 24-hour clock (default 17).

    Returns:
        dict with 'status' and 'available_slots' (list of {start, end} ISO strings).
    """
    try:
        service = get_calendar_service()
        tz = ZoneInfo(_timezone_name(service))
        day = datetime.fromisoformat(date).date()
        window_start = datetime(day.year, day.month, day.day, work_start_hour, 0, tzinfo=tz)
        window_end = datetime(day.year, day.month, day.day, work_end_hour, 0, tzinfo=tz)

        result = service.events().list(
            calendarId="primary",
            timeMin=window_start.isoformat(),
            timeMax=window_end.isoformat(),
            singleEvents=True,
            orderBy="startTime",
        ).execute()

        # Collect timed (non all-day) events as (start, end) busy intervals.
        busy = []
        for e in result.get("items", []):
            start = e["start"].get("dateTime")
            end = e["end"].get("dateTime")
            if start and end:
                busy.append((datetime.fromisoformat(start), datetime.fromisoformat(end)))

        # Sweep from the start of the working window, recording gaps big enough.
        needed = timedelta(minutes=duration_minutes)
        slots = []
        cursor = window_start
        for busy_start, busy_end in busy:
            if busy_start - cursor >= needed:
                slots.append({"start": cursor.isoformat(), "end": busy_start.isoformat()})
            if busy_end > cursor:
                cursor = busy_end
        if window_end - cursor >= needed:
            slots.append({"start": cursor.isoformat(), "end": window_end.isoformat()})

        return {
            "status": "success",
            "duration_minutes": duration_minutes,
            "available_slots": slots,
        }
    except Exception as e:
        return {"status": "error", "message": f"Could not find available slots: {e}"}


def create_event(
    summary: str,
    start_datetime: str,
    end_datetime: str,
    description: str = "",
    location: str = "",
) -> dict:
    """Create a new event on the user's primary calendar.

    Args:
        summary: Event title.
        start_datetime: ISO 8601 start (e.g. '2026-07-06T14:00:00').
        end_datetime: ISO 8601 end.
        description: Optional event description.
        location: Optional location.

    Returns:
        dict with 'status' and the created 'event' ({id, summary, start, end, link}).
    """
    try:
        service = get_calendar_service()
        tz_name = _timezone_name(service)
        tz = ZoneInfo(tz_name)
        body = {
            "summary": summary,
            "description": description,
            "location": location,
            "start": {"dateTime": _to_rfc3339(start_datetime, tz), "timeZone": tz_name},
            "end": {"dateTime": _to_rfc3339(end_datetime, tz), "timeZone": tz_name},
        }
        created = service.events().insert(calendarId="primary", body=body).execute()
        return {
            "status": "success",
            "event": {
                "id": created.get("id"),
                "summary": created.get("summary"),
                "start": created["start"].get("dateTime"),
                "end": created["end"].get("dateTime"),
                "link": created.get("htmlLink"),
            },
        }
    except Exception as e:
        return {"status": "error", "message": f"Could not create event: {e}"}


def check_conflicts(start_datetime: str, end_datetime: str) -> dict:
    """Check whether a proposed time window overlaps any existing events.

    Args:
        start_datetime: ISO 8601 start of the proposed window.
        end_datetime: ISO 8601 end of the proposed window.

    Returns:
        dict with 'status', 'has_conflict' (bool), and 'conflicts' (overlapping events).
    """
    try:
        service = get_calendar_service()
        tz = ZoneInfo(_timezone_name(service))
        # The Calendar API returns any event that intersects [timeMin, timeMax),
        # so anything it returns here is by definition a conflict.
        result = service.events().list(
            calendarId="primary",
            timeMin=_to_rfc3339(start_datetime, tz),
            timeMax=_to_rfc3339(end_datetime, tz),
            singleEvents=True,
            orderBy="startTime",
        ).execute()
        conflicts = [
            {
                "id": e.get("id"),
                "summary": e.get("summary", "(no title)"),
                "start": e["start"].get("dateTime", e["start"].get("date")),
                "end": e["end"].get("dateTime", e["end"].get("date")),
            }
            for e in result.get("items", [])
        ]
        return {"status": "success", "has_conflict": len(conflicts) > 0, "conflicts": conflicts}
    except Exception as e:
        return {"status": "error", "message": f"Could not check conflicts: {e}"}


def reschedule_event(
    event_id: str,
    new_start_datetime: str,
    new_end_datetime: str,
) -> dict:
    """Move an existing event to a new time.

    Args:
        event_id: The id of the event to move (get it from list_upcoming_events).
        new_start_datetime: ISO 8601 new start.
        new_end_datetime: ISO 8601 new end.

    Returns:
        dict with 'status' and the updated 'event' on success.
    """
    try:
        service = get_calendar_service()
        tz_name = _timezone_name(service)
        tz = ZoneInfo(tz_name)
        patch = {
            "start": {"dateTime": _to_rfc3339(new_start_datetime, tz), "timeZone": tz_name},
            "end": {"dateTime": _to_rfc3339(new_end_datetime, tz), "timeZone": tz_name},
        }
        updated = service.events().patch(
            calendarId="primary", eventId=event_id, body=patch
        ).execute()
        return {
            "status": "success",
            "event": {
                "id": updated.get("id"),
                "summary": updated.get("summary"),
                "start": updated["start"].get("dateTime"),
                "end": updated["end"].get("dateTime"),
            },
        }
    except Exception as e:
        return {"status": "error", "message": f"Could not reschedule event: {e}"}


calendar_tools = [
    list_upcoming_events,
    find_available_slots,
    create_event,
    check_conflicts,
    reschedule_event,
]
