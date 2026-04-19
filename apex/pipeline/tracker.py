"""
Application pipeline tracker.
Manages status transitions, follow-up scheduling, and interview prep triggers.
"""

import json
from datetime import datetime
from apex.database import (
    get_connection, get_applications_due_followup, mark_followup_sent,
    update_job_status, create_application, get_setting
)
from apex.intelligence.cover_letter import (
    generate_cover_letter, generate_followup_email, generate_interview_prep
)
from apex.intelligence.company_intel import get_company_intel

# Valid status transitions
TRANSITIONS = {
    "discovered":  ["matched", "skipped"],
    "matched":     ["queued", "skipped"],
    "queued":      ["applied", "skipped"],
    "applied":     ["responded", "rejected", "skipped"],
    "responded":   ["interview", "rejected"],
    "interview":   ["offer", "rejected"],
    "offer":       ["accepted", "declined"],
    "accepted":    [],
    "rejected":    [],
    "declined":    [],
    "skipped":     [],
}

STATUS_LABELS = {
    "discovered":  "Discovered",
    "matched":     "Matched",
    "queued":      "In Queue",
    "applied":     "Applied",
    "responded":   "Responded",
    "interview":   "Interview",
    "offer":       "Offer",
    "accepted":    "Accepted",
    "rejected":    "Rejected",
    "declined":    "Declined",
    "skipped":     "Skipped",
}


def transition_status(job_id: str, new_status: str) -> bool:
    """Move a job to a new status if the transition is valid."""
    with get_connection() as conn:
        row = conn.execute("SELECT status FROM jobs WHERE id=?", (job_id,)).fetchone()
    if not row:
        return False
    current = row["status"]
    if new_status not in TRANSITIONS.get(current, []):
        return False
    update_job_status(job_id, new_status)

    # Trigger side effects
    if new_status == "responded":
        _on_responded(job_id)
    elif new_status == "interview":
        _on_interview_scheduled(job_id)

    return True


def _on_responded(job_id: str) -> None:
    """When a company responds: send email alert + generate interview prep package."""
    with get_connection() as conn:
        job = conn.execute("SELECT * FROM jobs WHERE id=?", (job_id,)).fetchone()
    if not job:
        return
    job = dict(job)

    # Email alert — replaces Twilio SMS
    try:
        from apex.notifications.gmail_client import notify_company_responded
        notify_company_responded(job)
        print(f"  [tracker] Response alert emailed for {job['company']} - {job['title']}")
    except Exception as e:
        print(f"  [tracker] Email alert failed: {e}")

    # Generate interview prep package
    try:
        company_intel = get_company_intel(job["company"])
        prep = generate_interview_prep(job, company_intel)
        _save_prep_package(job_id, prep)
        print(f"  [tracker] Interview prep generated for {job['company']} - {job['title']}")
    except Exception as e:
        print(f"  [tracker] Could not generate prep for {job_id}: {e}")


def _on_interview_scheduled(job_id: str) -> None:
    print(f"  [tracker] Interview scheduled for job {job_id} — update Google Calendar manually or via notif module")


def _save_prep_package(job_id: str, prep: dict) -> None:
    import hashlib
    pid = hashlib.md5(f"prep_{job_id}".encode()).hexdigest()[:12]
    with get_connection() as conn:
        conn.execute("""
            INSERT OR REPLACE INTO interview_prep
                (id, job_id, company_brief, questions, talking_points, salary_intel)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            pid, job_id,
            prep.get("company_brief", ""),
            json.dumps(prep.get("likely_questions", [])),
            json.dumps(prep.get("talking_points", [])),
            prep.get("salary_intel", "")
        ))


def process_queue_item(job_id: str, approved: bool,
                        edited_cover_letter: str | None = None) -> dict:
    """
    Process a queued job — either apply or skip.
    Returns {"success": bool, "application_id": str|None, "error": str|None}
    """
    with get_connection() as conn:
        job = conn.execute("SELECT * FROM jobs WHERE id=?", (job_id,)).fetchone()
    if not job:
        return {"success": False, "error": "Job not found"}
    job = dict(job)

    if not approved:
        update_job_status(job_id, "skipped")
        return {"success": True, "skipped": True}

    # Generate cover letter if not provided
    cover_letter = edited_cover_letter
    if not cover_letter:
        try:
            company_intel = get_company_intel(job["company"])
            tone = "formal" if job.get("requires_clearance") else "direct"
            cover_letter = generate_cover_letter(job, company_intel, tone=tone)
        except Exception as e:
            cover_letter = f"[Cover letter generation failed: {e}]"

    # Determine resume variant
    resume_variant = job.get("resume_variant") or (
        "defense_analytics" if job.get("requires_clearance") else "tech_analytics"
    )

    # Attempt automation
    result = _attempt_apply(job, cover_letter, resume_variant)

    if result["success"]:
        aid = create_application(
            job_id=job_id,
            cover_letter=cover_letter,
            resume_variant=resume_variant,
            method=result.get("method", "manual"),
        )
        return {"success": True, "application_id": aid}
    else:
        # Mark as queued with manual flag
        update_job_status(job_id, "queued")
        return {"success": False, "error": result.get("error"), "manual_required": True,
                "cover_letter": cover_letter, "url": job.get("url")}


def _attempt_apply(job: dict, cover_letter: str, resume_variant: str) -> dict:
    """
    Route to the correct automation based on the job URL.
    Priority: LinkedIn Easy Apply → Lever → Greenhouse → Indeed → manual
    """
    url = (job.get("url") or "").lower()

    # LinkedIn Easy Apply
    if "linkedin.com" in url:
        from apex.automation.linkedin_apply import apply_linkedin_easy_apply
        return apply_linkedin_easy_apply(job, cover_letter, resume_variant)

    # Lever ATS  (jobs.lever.co/...)
    if "lever.co" in url:
        from apex.automation.lever_apply import apply_lever
        return apply_lever(job, cover_letter, resume_variant)

    # Greenhouse ATS  (boards.greenhouse.io/... or *.greenhouse.io/...)
    if "greenhouse.io" in url:
        from apex.automation.greenhouse_apply import apply_greenhouse
        return apply_greenhouse(job, cover_letter, resume_variant)

    # Indeed Quick Apply
    if "indeed.com" in url:
        from apex.automation.indeed_apply import apply_indeed
        return apply_indeed(job, cover_letter, resume_variant)

    # Unknown ATS — return manual flag with pre-filled cover letter
    return {
        "success": False,
        "method": "manual",
        "error": f"Manual apply required — open: {job.get('url')}",
        "cover_letter": cover_letter,
    }


def run_followups() -> dict:
    """Send follow-up emails for applications with no response."""
    from apex.notifications.gmail_client import send_email

    sent_1 = sent_2 = 0

    # Day-5 follow-ups
    for app in get_applications_due_followup(day=1):
        try:
            job = {"title": app["title"], "company": app["company"], "url": app["url"]}
            body = generate_followup_email(job, app, day=1)
            subject = f"Following up — {app['title']} at {app['company']}"
            send_email(to=None, subject=subject, body=body, job_context=app)
            mark_followup_sent(app["id"], day=1)
            sent_1 += 1
        except Exception as e:
            print(f"  [tracker] Follow-up 1 failed for {app['id']}: {e}")

    # Day-10 follow-ups
    for app in get_applications_due_followup(day=2):
        try:
            job = {"title": app["title"], "company": app["company"], "url": app["url"]}
            body = generate_followup_email(job, app, day=2)
            subject = f"Re: {app['title']} at {app['company']}"
            send_email(to=None, subject=subject, body=body, job_context=app)
            mark_followup_sent(app["id"], day=2)
            sent_2 += 1
        except Exception as e:
            print(f"  [tracker] Follow-up 2 failed for {app['id']}: {e}")

    return {"followup_1_sent": sent_1, "followup_2_sent": sent_2}


def auto_apply_pass() -> dict:
    """Process all auto-apply eligible jobs (score >= threshold)."""
    auto_threshold = get_setting("system.auto_apply_threshold", 88)
    auto_mode = get_setting("system.auto_mode", False)

    if not auto_mode:
        return {"skipped": "auto_mode disabled"}

    with get_connection() as conn:
        jobs = conn.execute("""
            SELECT * FROM jobs
            WHERE status = 'queued'
              AND action = 'auto_apply'
              AND match_score >= ?
            ORDER BY match_score DESC
            LIMIT 20
        """, (auto_threshold,)).fetchall()

    applied = errors = 0
    for job in jobs:
        result = process_queue_item(dict(job)["id"], approved=True)
        if result.get("success") and not result.get("manual_required"):
            applied += 1
        else:
            errors += 1

    return {"auto_applied": applied, "errors": errors}
