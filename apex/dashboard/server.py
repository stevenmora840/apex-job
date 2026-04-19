"""
FastAPI dashboard server.
Serves the static dashboard and provides all REST API endpoints.
"""

import json
import os
import asyncio
import time
from pathlib import Path
from typing import Optional
from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect, Query
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel
import jwt

from apex.database import (
    init_db, get_queue, get_pipeline, get_stats,
    update_job_status, skip_job, get_setting, set_setting, get_connection
)
from apex.pipeline.tracker import process_queue_item, transition_status

app = FastAPI(title="APEX Job Dashboard", version="1.0.0")

# JWT Secret for WebSocket authentication
JWT_SECRET = os.getenv("JWT_SECRET", "apex-job-secret-key-change-in-prod")

STATIC_DIR = Path(__file__).parent / "static"
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


@app.on_event("startup")
def startup():
    init_db()


# ── Serve Dashboard ───────────────────────────────────────────────────────────

@app.get("/")
def root():
    return FileResponse(str(STATIC_DIR / "index.html"))


@app.get("/api/v1/token")
def get_ws_token():
    """Generate a JWT token for WebSocket connections."""
    import time
    import uuid
    payload = {
        "sub": str(uuid.uuid4()),
        "exp": int(time.time()) + 3600,  # 1 hour expiry
        "type": "access"
    }
    token = jwt.encode(payload, JWT_SECRET, algorithm="HS256")
    return {"token": token}


# ── Queue API ─────────────────────────────────────────────────────────────────

@app.get("/api/queue")
def api_queue():
    jobs = get_queue(limit=100)
    for j in jobs:
        if j.get("strengths"):
            try:
                j["strengths"] = json.loads(j["strengths"])
            except Exception:
                j["strengths"] = []
        if j.get("gaps"):
            try:
                j["gaps"] = json.loads(j["gaps"])
            except Exception:
                j["gaps"] = []
    return {"jobs": jobs, "count": len(jobs)}


class ApprovePayload(BaseModel):
    cover_letter: Optional[str] = None


@app.post("/api/queue/{job_id}/approve")
def api_approve(job_id: str, payload: ApprovePayload):
    result = process_queue_item(job_id, approved=True,
                                edited_cover_letter=payload.cover_letter)
    if result.get("manual_required"):
        return {"status": "manual_required", **result}
    if not result.get("success"):
        raise HTTPException(status_code=500, detail=result.get("error"))
    return {"status": "applied", **result}


@app.post("/api/queue/{job_id}/skip")
def api_skip(job_id: str):
    skip_job(job_id)
    return {"status": "skipped"}


@app.post("/api/queue/approve-all")
def api_approve_all():
    """Approve all jobs at or above the review threshold."""
    threshold = get_setting("system.review_threshold", 72)
    with get_connection() as conn:
        jobs = conn.execute("""
            SELECT id FROM jobs
            WHERE status='queued' AND match_score >= ?
            ORDER BY match_score DESC
        """, (threshold,)).fetchall()

    results = {"applied": 0, "manual_required": 0, "errors": 0}
    for row in jobs:
        result = process_queue_item(row["id"], approved=True)
        if result.get("success") and not result.get("manual_required"):
            results["applied"] += 1
        elif result.get("manual_required"):
            results["manual_required"] += 1
        else:
            results["errors"] += 1

    return results


# ── Pipeline API ──────────────────────────────────────────────────────────────

@app.get("/api/pipeline")
def api_pipeline(status: Optional[str] = None):
    jobs = get_pipeline(status_filter=status)
    return {"jobs": jobs, "count": len(jobs)}


@app.post("/api/pipeline/{job_id}/status")
def api_update_status(job_id: str, body: dict):
    new_status = body.get("status")
    if not new_status:
        raise HTTPException(status_code=400, detail="status required")
    ok = transition_status(job_id, new_status)
    if not ok:
        raise HTTPException(status_code=400, detail=f"Invalid status transition to '{new_status}'")
    return {"status": new_status}


@app.get("/api/pipeline/{job_id}/prep")
def api_get_prep(job_id: str):
    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM interview_prep WHERE job_id=?", (job_id,)
        ).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="No prep package found")
    prep = dict(row)
    for field in ["questions", "talking_points"]:
        if prep.get(field):
            try:
                prep[field] = json.loads(prep[field])
            except Exception:
                pass
    return prep


# ── Cover Letter API ──────────────────────────────────────────────────────────

@app.post("/api/jobs/{job_id}/cover-letter")
def api_generate_cover_letter(job_id: str):
    with get_connection() as conn:
        job = conn.execute("SELECT * FROM jobs WHERE id=?", (job_id,)).fetchone()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    job = dict(job)

    try:
        from apex.intelligence.cover_letter import generate_cover_letter
        from apex.intelligence.company_intel import get_company_intel
        intel = get_company_intel(job["company"])
        tone = "formal" if job.get("requires_clearance") else "direct"
        letter = generate_cover_letter(job, intel, tone=tone)
        return {"cover_letter": letter}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ── Stats / Performance Tracker API ──────────────────────────────────────────

@app.get("/api/stats")
def api_stats():
    return get_stats()


# ── Settings API ──────────────────────────────────────────────────────────────

@app.get("/api/settings")
def api_get_settings():
    keys = [
        "system.auto_mode",
        "system.auto_apply_threshold",
        "system.review_threshold",
        "system.max_applications_per_day",
        "system.discovery_interval_hours",
        "sources.indeed",
        "sources.usajobs",
        "sources.clearance_jobs",
        "sources.linkedin",
        "sources.wellfound",
        "sources.direct_careers",
        "notifications.email_digest",
        "notifications.email_on_response",
        "notifications.email_on_new_matches",
    ]
    return {k: get_setting(k) for k in keys}


@app.post("/api/settings")
def api_update_settings(body: dict):
    for key, value in body.items():
        set_setting(key, value)
    return {"updated": list(body.keys())}


@app.post("/api/settings/auto-mode")
def api_toggle_auto_mode(body: dict):
    enabled = bool(body.get("enabled", False))
    set_setting("system.auto_mode", enabled)
    return {"auto_mode": enabled}


# ── Hunter / Recruiter Email API ─────────────────────────────────────────────

@app.get("/api/hunter/usage")
def api_hunter_usage():
    """Check remaining Hunter.io API credits."""
    from apex.notifications.hunter_client import check_usage
    return check_usage()


@app.post("/api/hunter/find")
def api_hunter_find(body: dict):
    """Find a recruiter email for a company."""
    company = body.get("company")
    domain = body.get("domain")
    if not company:
        raise HTTPException(status_code=400, detail="company required")
    from apex.notifications.hunter_client import find_recruiter_email
    result = find_recruiter_email(company, domain)
    if not result:
        raise HTTPException(status_code=404, detail="No contact found")
    return result


# ── Actions API ───────────────────────────────────────────────────────────────

@app.post("/api/actions/discover")
def api_discover():
    """Trigger a discovery run (runs in background via scheduler normally)."""
    try:
        from apex.discovery.watchlist_scraper import run_all_scrapers
        counts = run_all_scrapers()
        return {"status": "complete", "new_jobs": counts}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/actions/match")
def api_match():
    """Score all unmatched jobs."""
    try:
        from apex.intelligence.matcher import run_matching_pass
        result = run_matching_pass(batch_size=50)
        return {"status": "complete", **result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/actions/followups")
def api_followups():
    """Process all due follow-up emails."""
    try:
        from apex.pipeline.tracker import run_followups
        result = run_followups()
        return {"status": "complete", **result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/actions/auto-apply")
def api_auto_apply():
    """Run auto-apply pass (only if auto_mode is enabled)."""
    try:
        from apex.pipeline.tracker import auto_apply_pass
        result = auto_apply_pass()
        return {"status": "complete", **result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ── Health Check Endpoint ─────────────────────────────────────────────────────

@app.get("/health")
def health_check():
    """Health check endpoint for monitoring."""
    try:
        with get_connection() as conn:
            conn.execute("SELECT 1").fetchone()
        db_status = "healthy"
    except Exception as e:
        db_status = f"unhealthy: {str(e)}"

    return {
        "status": "healthy" if db_status == "healthy" else "degraded",
        "version": "1.0.0",
        "database": db_status,
        "timestamp": int(time.time())
    }


# ── WebSocket Stream (Real-time Updates) ──────────────────────────────────────

def verify_token(token: str) -> bool:
    """Verify JWT token from WebSocket connection."""
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=["HS256"])
        return payload.get("type") == "access"
    except Exception:
        return False


@app.websocket("/ws/v1/stream")
async def websocket_stream(websocket: WebSocket, token: str = Query(None)):
    """WebSocket endpoint for real-time dashboard updates."""
    # Verify token
    if not token or not verify_token(token):
        await websocket.close(code=1008, reason="Unauthorized")
        return

    await websocket.accept()

    try:
        last_queue_hash = None
        last_stats_hash = None
        last_pipeline_hash = None

        while True:
            try:
                # Get current data
                queue = get_queue(limit=100)
                stats = get_stats()
                pipeline = get_pipeline()

                # Hash the data to detect changes
                queue_hash = hash(json.dumps(queue, sort_keys=True, default=str))
                stats_hash = hash(json.dumps(stats, sort_keys=True, default=str))
                pipeline_hash = hash(json.dumps(pipeline, sort_keys=True, default=str))

                # Send updates if data changed
                if queue_hash != last_queue_hash:
                    # Parse JSON fields in queue items
                    for j in queue:
                        if j.get("strengths"):
                            try:
                                j["strengths"] = json.loads(j["strengths"])
                            except:
                                j["strengths"] = []
                        if j.get("gaps"):
                            try:
                                j["gaps"] = json.loads(j["gaps"])
                            except:
                                j["gaps"] = []

                    await websocket.send_json({
                        "type": "queue_update",
                        "data": {"jobs": queue, "count": len(queue)}
                    })
                    last_queue_hash = queue_hash

                if stats_hash != last_stats_hash:
                    await websocket.send_json({
                        "type": "stats_update",
                        "data": stats
                    })
                    last_stats_hash = stats_hash

                if pipeline_hash != last_pipeline_hash:
                    await websocket.send_json({
                        "type": "pipeline_update",
                        "data": {"jobs": pipeline, "count": len(pipeline)}
                    })
                    last_pipeline_hash = pipeline_hash

                # Send heartbeat every 5 seconds
                await websocket.send_json({
                    "type": "heartbeat",
                    "timestamp": int(time.time())
                })

                # Check for incoming messages (to detect client disconnect)
                await asyncio.wait_for(websocket.receive_text(), timeout=5.0)

            except asyncio.TimeoutError:
                # No incoming message, just continue (expected)
                continue
            except Exception as e:
                # Send error and close
                try:
                    await websocket.send_json({
                        "type": "error",
                        "message": str(e)
                    })
                except:
                    pass
                break

    except WebSocketDisconnect:
        pass
    except Exception as e:
        try:
            await websocket.close(code=1011, reason=str(e))
        except:
            pass
