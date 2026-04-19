"""
Hunter.io integration — finds verified recruiter emails for target companies.
Free tier: 25 searches/month. Used for cold outreach after applying.

API docs: https://hunter.io/api-documentation/v2
"""

import os
import json
import hashlib
import httpx
from apex.database import get_connection

HUNTER_API = "https://api.hunter.io/v2"


def find_recruiter_email(company_name: str, domain: str | None = None) -> dict | None:
    """
    Find a recruiter or HR contact at a company via Hunter.io.
    Returns the best contact dict or None if not found.

    Result shape:
    {
      "email": "jane@company.com",
      "first_name": "Jane",
      "last_name": "Smith",
      "position": "Recruiter",
      "confidence": 94,
      "linkedin": "..."
    }
    """
    api_key = os.environ.get("HUNTER_API_KEY")
    if not api_key:
        return None

    # Resolve domain from company name if not provided
    search_domain = domain or _resolve_domain(company_name)
    if not search_domain:
        return None

    # Check cache first
    cached = _get_cached(search_domain)
    if cached:
        return cached

    try:
        resp = httpx.get(
            f"{HUNTER_API}/domain-search",
            params={
                "domain": search_domain,
                "api_key": api_key,
                "limit": 10,
                "type": "personal",           # personal emails only (not generic)
                "seniority": "senior,executive",
            },
            timeout=10,
        )
        resp.raise_for_status()
        data = resp.json().get("data", {})
        emails = data.get("emails", [])

        if not emails:
            return None

        # Rank by recruiter/HR keywords, then by confidence score
        recruiter_keywords = {
            "recruit", "talent", "hr", "human resources",
            "people", "hiring", "staffing", "acquisition"
        }

        def rank_contact(c: dict) -> int:
            position = (c.get("position") or "").lower()
            dept = (c.get("department") or "").lower()
            score = c.get("confidence", 0)
            if any(kw in position or kw in dept for kw in recruiter_keywords):
                score += 50
            return score

        best = max(emails, key=rank_contact)
        result = {
            "email": best.get("value"),
            "first_name": best.get("first_name", ""),
            "last_name": best.get("last_name", ""),
            "position": best.get("position", ""),
            "confidence": best.get("confidence", 0),
            "linkedin": best.get("linkedin", ""),
            "domain": search_domain,
            "company": company_name,
        }

        _cache_contact(search_domain, result)
        return result

    except Exception as e:
        print(f"  [hunter] Error for {search_domain}: {e}")
        return None


def verify_email(email: str) -> dict:
    """
    Verify if a specific email address is valid via Hunter.
    Returns {"result": "deliverable"|"risky"|"undeliverable", "score": int}
    """
    api_key = os.environ.get("HUNTER_API_KEY")
    if not api_key:
        return {"result": "unknown", "score": 0}

    try:
        resp = httpx.get(
            f"{HUNTER_API}/email-verifier",
            params={"email": email, "api_key": api_key},
            timeout=10,
        )
        resp.raise_for_status()
        data = resp.json().get("data", {})
        return {
            "result": data.get("result", "unknown"),
            "score": data.get("score", 0),
        }
    except Exception:
        return {"result": "unknown", "score": 0}


def check_usage() -> dict:
    """Check remaining Hunter.io API credits."""
    api_key = os.environ.get("HUNTER_API_KEY")
    if not api_key:
        return {"searches_available": 0, "searches_used": 0}
    try:
        resp = httpx.get(
            f"{HUNTER_API}/account",
            params={"api_key": api_key},
            timeout=10,
        )
        data = resp.json().get("data", {})
        requests = data.get("requests", {})
        searches = requests.get("searches", {})
        return {
            "searches_used": searches.get("used", 0),
            "searches_available": searches.get("available", 0),
            "plan": data.get("plan_name", "free"),
        }
    except Exception:
        return {"searches_available": 0, "searches_used": 0}


def _resolve_domain(company_name: str) -> str | None:
    """Look up company domain from our watchlist or DB."""
    from pathlib import Path
    watchlist_path = Path(__file__).parent.parent.parent / "config" / "watchlist.json"
    if watchlist_path.exists():
        with open(watchlist_path) as f:
            companies = json.load(f).get("priority_companies", [])
        for c in companies:
            if c["name"].lower() == company_name.lower():
                return c.get("domain")

    with get_connection() as conn:
        row = conn.execute(
            "SELECT domain FROM companies WHERE lower(name)=?",
            (company_name.lower(),)
        ).fetchone()
        if row and row["domain"]:
            return row["domain"]

    return None


def _get_cached(domain: str) -> dict | None:
    """Return cached recruiter contact for a domain (from companies table notes field)."""
    cid = hashlib.md5(f"hunter_{domain}".encode()).hexdigest()[:12]
    with get_connection() as conn:
        row = conn.execute(
            "SELECT notes FROM companies WHERE id=?", (cid,)
        ).fetchone()
    if row and row["notes"]:
        try:
            data = json.loads(row["notes"])
            if data.get("_hunter_contact"):
                return data["_hunter_contact"]
        except Exception:
            pass
    return None


def _cache_contact(domain: str, contact: dict) -> None:
    """Cache the recruiter contact so we don't burn API credits on repeat lookups."""
    cid = hashlib.md5(f"hunter_{domain}".encode()).hexdigest()[:12]
    with get_connection() as conn:
        conn.execute("""
            INSERT OR REPLACE INTO companies (id, name, domain, notes)
            VALUES (?, ?, ?, ?)
        """, (cid, contact.get("company", domain), domain,
              json.dumps({"_hunter_contact": contact})))
