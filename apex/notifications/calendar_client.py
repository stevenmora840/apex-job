"""
Google Calendar integration.
Creates interview events with prep package attached as description.
"""

import os
import json
from pathlib import Path
from datetime import datetime, timedelta

CREDENTIALS_PATH = Path(os.environ.get("GMAIL_CREDENTIALS_PATH", "config/gmail_credentials.json"))
TOKEN_PATH = Path(os.environ.get("GCAL_TOKEN_PATH", "config/gcal_token.json"))

SCOPES = ["https://www.googleapis.com/auth/calendar"]


def _get_service():
    try:
        from google.oauth2.credentials import Credentials
        from google.auth.transport.requests import Request
        from google_auth_oauthlib.flow import InstalledAppFlow
        from googleapiclient.discovery import build
    except ImportError:
        raise RuntimeError("Install google-api-python-client and google-auth-oauthlib")

    creds = None
    if TOKEN_PATH.exists():
        creds = Credentials.from_authorized_user_file(str(TOKEN_PATH), SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            if not CREDENTIALS_PATH.exists():
                raise RuntimeError(f"Calendar credentials not found at {CREDENTIALS_PATH}")
            flow = InstalledAppFlow.from_client_secrets_file(str(CREDENTIALS_PATH), SCOPES)
            creds = flow.run_local_server(port=0)
        with open(str(TOKEN_PATH), "w") as f:
            f.write(creds.to_json())

    return build("calendar", "v3", credentials=creds)


def create_interview_event(job: dict, interview_dt: datetime,
                            duration_minutes: int = 60,
                            prep_package: dict | None = None) -> str | None:
    """
    Create a Google Calendar event for an interview.
    Returns the event ID or None on failure.
    """
    try:
        service = _get_service()

        description_lines = [
            f"INTERVIEW: {job['title']} at {job['company']}",
            f"Job URL: {job.get('url', 'N/A')}",
            "",
        ]

        if prep_package:
            description_lines += [
                "── COMPANY BRIEF ──",
                prep_package.get("company_brief", ""),
                "",
                "── LIKELY QUESTIONS ──",
            ]
            for q in prep_package.get("likely_questions", [])[:5]:
                description_lines.append(f"• {q}")
            description_lines += [
                "",
                "── SALARY INTEL ──",
                prep_package.get("salary_intel", ""),
                "",
                "── PREP CHECKLIST ──",
            ]
            for item in prep_package.get("prep_checklist", []):
                description_lines.append(f"☐ {item}")

        event = {
            "summary": f"Interview: {job['title']} @ {job['company']}",
            "description": "\n".join(description_lines),
            "start": {
                "dateTime": interview_dt.isoformat(),
                "timeZone": "America/Los_Angeles",
            },
            "end": {
                "dateTime": (interview_dt + timedelta(minutes=duration_minutes)).isoformat(),
                "timeZone": "America/Los_Angeles",
            },
            "reminders": {
                "useDefault": False,
                "overrides": [
                    {"method": "email", "minutes": 1440},   # 24 hours
                    {"method": "popup", "minutes": 60},      # 1 hour
                ],
            },
            "colorId": "2",  # Sage green
        }

        created = service.events().insert(calendarId="primary", body=event).execute()
        print(f"  [calendar] Event created: {created.get('htmlLink')}")
        return created["id"]
    except Exception as e:
        print(f"  [calendar] Failed to create event: {e}")
        return None
