"""
Gmail API client.
All notifications (alerts, follow-ups, digests, interview prep) go to stevenmora840@gmail.com.
Requires OAuth credentials — see SETUP.md.
"""

import os
import base64
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from pathlib import Path
from datetime import datetime

CREDENTIALS_PATH = Path(os.environ.get("GMAIL_CREDENTIALS_PATH", "config/gmail_credentials.json"))
TOKEN_PATH = Path(os.environ.get("GMAIL_TOKEN_PATH", "config/gmail_token.json"))
YOUR_EMAIL = "stevenmora840@gmail.com"

SCOPES = [
    "https://www.googleapis.com/auth/gmail.send",
    "https://www.googleapis.com/auth/gmail.readonly",
]


def _get_service():
    """Get authenticated Gmail service. Runs OAuth flow on first use."""
    try:
        from google.oauth2.credentials import Credentials
        from google.auth.transport.requests import Request
        from google_auth_oauthlib.flow import InstalledAppFlow
        from googleapiclient.discovery import build
    except ImportError:
        raise RuntimeError("Install: pip install google-api-python-client google-auth-oauthlib")

    creds = None
    if TOKEN_PATH.exists():
        creds = Credentials.from_authorized_user_file(str(TOKEN_PATH), SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            if not CREDENTIALS_PATH.exists():
                raise RuntimeError(
                    f"Gmail credentials not found at {CREDENTIALS_PATH}.\n"
                    "See SETUP.md → Step 4 for instructions."
                )
            flow = InstalledAppFlow.from_client_secrets_file(str(CREDENTIALS_PATH), SCOPES)
            creds = flow.run_local_server(port=0)
        with open(str(TOKEN_PATH), "w") as f:
            f.write(creds.to_json())

    return build("gmail", "v1", credentials=creds)


def send_email(to: str | None, subject: str, body: str,
               html_body: str | None = None) -> bool:
    """
    Send an email via Gmail API. Defaults to YOUR_EMAIL if `to` is None.
    Supports optional HTML body for richer formatting.
    """
    recipient = to or YOUR_EMAIL
    try:
        service = _get_service()
        msg = MIMEMultipart("alternative")
        msg["To"] = recipient
        msg["From"] = YOUR_EMAIL
        msg["Subject"] = subject
        msg.attach(MIMEText(body, "plain"))
        if html_body:
            msg.attach(MIMEText(html_body, "html"))
        raw = base64.urlsafe_b64encode(msg.as_bytes()).decode()
        service.users().messages().send(userId="me", body={"raw": raw}).execute()
        return True
    except Exception as e:
        print(f"  [gmail] Send failed: {e}")
        return False


# ── Notification types ────────────────────────────────────────────────────────

def notify_company_responded(job: dict) -> bool:
    """
    Email alert when a company responds to an application.
    Replaces the old Twilio SMS — arrives in your inbox immediately.
    """
    subject = f"🎯 Response from {job.get('company')} — {job.get('title')}"
    body = (
        f"A company responded to your application!\n\n"
        f"  Role:     {job.get('title')}\n"
        f"  Company:  {job.get('company')}\n"
        f"  Applied:  {job.get('applied_at', 'N/A')}\n"
        f"  URL:      {job.get('url', 'N/A')}\n\n"
        f"Update the status in your dashboard:\n"
        f"http://localhost:8000\n\n"
        f"— APEX Job"
    )
    return send_email(YOUR_EMAIL, subject, body)


def notify_interview_scheduled(job: dict, interview_time: str = "") -> bool:
    """Email when you mark a job as 'interview' status."""
    subject = f"📅 Interview Prep Ready — {job.get('company')}"
    body = (
        f"Interview prep package generated!\n\n"
        f"  Role:     {job.get('title')}\n"
        f"  Company:  {job.get('company')}\n"
        f"  Time:     {interview_time or 'TBD'}\n\n"
        f"View your prep package in the dashboard:\n"
        f"http://localhost:8000\n\n"
        f"— APEX Job"
    )
    return send_email(YOUR_EMAIL, subject, body)


def notify_new_queue_items(count: int, top_jobs: list[dict]) -> bool:
    """Email when new high-scoring jobs enter the review queue."""
    if count == 0:
        return True
    subject = f"⚡ {count} new job matches in your queue"
    lines = [
        f"{count} new jobs are ready for your review.\n",
        "TOP MATCHES:",
        "-" * 40,
    ]
    for j in top_jobs[:5]:
        lines.append(f"  [{j.get('match_score', '?')}/100] {j['title']} @ {j['company']}")
        if j.get("url"):
            lines.append(f"           {j['url']}")
    lines += [
        "",
        "Review and approve at: http://localhost:8000",
        "",
        "— APEX Job",
    ]
    return send_email(YOUR_EMAIL, subject, "\n".join(lines))


def send_daily_digest(stats: dict, new_jobs: list[dict]) -> bool:
    """Daily summary email — pipeline stats + new matches."""
    today = datetime.now().strftime("%B %d, %Y")
    subject = f"APEX Job — Daily Digest · {today}"

    applied   = stats.get("total_applied", 0)
    responded = stats.get("total_responded", 0)
    rr        = stats.get("response_rate", 0)
    interviews= stats.get("total_interview", 0)
    offers    = stats.get("total_offer", 0)

    lines = [
        f"APEX Job — Daily Digest for {today}",
        "=" * 50,
        "",
        "PIPELINE",
        f"  Applied:     {applied}",
        f"  Responded:   {responded}  ({rr}% response rate)",
        f"  Interviews:  {interviews}",
        f"  Offers:      {offers}",
        "",
    ]

    if new_jobs:
        lines += [f"NEW MATCHES ({len(new_jobs)} jobs)", "-" * 30]
        for j in new_jobs[:10]:
            score = j.get("match_score", "?")
            cl_req = " [CLEARANCE]" if j.get("requires_clearance") else ""
            lines.append(f"  [{score}/100]{cl_req} {j['title']} @ {j['company']}")
            if j.get("url"):
                lines.append(f"           {j['url']}")
        lines.append("")

    lines += [
        "Dashboard: http://localhost:8000",
        "",
        "— APEX Job System",
    ]

    return send_email(YOUR_EMAIL, subject, "\n".join(lines))


def send_followup_email(to_address: str, subject: str, body: str) -> bool:
    """Send a follow-up email to a recruiter/company."""
    return send_email(to_address, subject, body)
