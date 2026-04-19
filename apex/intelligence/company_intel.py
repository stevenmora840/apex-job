"""
Company intelligence engine.
Scores company health/growth using Google News RSS (free, no API key),
watchlist signals, and heuristics.

Google News RSS: https://news.google.com/rss/search?q={company}&hl=en-US&gl=US&ceid=US:en
No API key required. Real-time. No rate limits for reasonable usage.
"""

import json
import hashlib
import feedparser
import httpx
from pathlib import Path
from urllib.parse import quote_plus
from apex.database import get_connection

WATCHLIST_PATH = Path(__file__).parent.parent.parent / "config" / "watchlist.json"

GOOGLE_NEWS_RSS = "https://news.google.com/rss/search"

NEGATIVE_WORDS = {
    "layoff", "layoffs", "lawsuit", "fraud", "decline", "loss", "losses",
    "scandal", "bankrupt", "bankruptcy", "shutdown", "fired", "collapse",
    "investigation", "fine", "penalty", "breach", "hack", "restructur",
    "cuts", "downsizing", "struggling", "losses", "deficit"
}
POSITIVE_WORDS = {
    "funding", "raises", "raised", "growth", "expands", "expansion",
    "wins", "contract", "hire", "hiring", "launch", "launches", "partnership",
    "revenue", "profit", "record", "acquisition", "ipo", "valuation",
    "milestone", "awarded", "selected", "investment", "series"
}


def _load_watchlist() -> dict:
    if not WATCHLIST_PATH.exists():
        return {}
    with open(WATCHLIST_PATH) as f:
        data = json.load(f)
    return {c["name"].lower(): c for c in data.get("priority_companies", [])}


def get_company_intel(company_name: str) -> dict:
    """Get cached or freshly fetched company intel."""
    cid = hashlib.md5(company_name.lower().encode()).hexdigest()[:12]
    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM companies WHERE id=? OR lower(name)=?",
            (cid, company_name.lower())
        ).fetchone()
        if row:
            return dict(row)

    intel = _build_intel(company_name)
    _cache_intel(company_name, intel)
    return intel


def _build_intel(company_name: str) -> dict:
    watchlist = _load_watchlist()
    wl_entry = watchlist.get(company_name.lower(), {})

    intel = {
        "name": company_name,
        "domain": wl_entry.get("domain", ""),
        "industry": wl_entry.get("industry", "Unknown"),
        "funding_stage": wl_entry.get("growth_signal", ""),
        "notes": wl_entry.get("notes", ""),
        "watchlist": bool(wl_entry),
        "growth_score": _estimate_growth_score(company_name, wl_entry),
        "health_score": 70,
        "news_sentiment": "neutral",
        "news_summary": "",
    }

    # Always fetch from Google News RSS — free, no key needed
    news = _fetch_google_news(company_name)
    intel.update(news)

    # Adjust health score from sentiment
    if intel["news_sentiment"] == "positive":
        intel["health_score"] = min(intel["health_score"] + 10, 100)
    elif intel["news_sentiment"] == "negative":
        intel["health_score"] = max(intel["health_score"] - 15, 10)

    return intel


def _fetch_google_news(company_name: str) -> dict:
    """
    Fetch recent news for a company using Google News RSS.
    Free, no API key, real-time results.
    """
    try:
        query = quote_plus(f'"{company_name}"')
        url = f"{GOOGLE_NEWS_RSS}?q={query}&hl=en-US&gl=US&ceid=US:en"

        feed = feedparser.parse(url)
        entries = feed.entries[:5]

        if not entries:
            return {"news_sentiment": "neutral", "news_summary": "No recent news found."}

        headlines = [e.get("title", "") for e in entries[:3]]
        summary = " | ".join(h for h in headlines if h)

        text_lower = summary.lower()
        neg_count = sum(1 for w in NEGATIVE_WORDS if w in text_lower)
        pos_count = sum(1 for w in POSITIVE_WORDS if w in text_lower)

        if neg_count > pos_count:
            sentiment = "negative"
        elif pos_count > neg_count:
            sentiment = "positive"
        else:
            sentiment = "neutral"

        return {
            "news_sentiment": sentiment,
            "news_summary": summary[:400],
        }

    except Exception as e:
        return {
            "news_sentiment": "neutral",
            "news_summary": f"News fetch skipped: {e}",
        }


def _estimate_growth_score(company_name: str, wl_entry: dict) -> int:
    """Heuristic growth score based on watchlist tier and signals."""
    if not wl_entry:
        return 60

    tier = wl_entry.get("tier", 3)
    signal = wl_entry.get("growth_signal", "").lower()
    base = {1: 90, 2: 75, 3: 65}.get(tier, 60)

    for keyword in ["series e", "series f", "unicorn", "ipo", "acquisition", "billion"]:
        if keyword in signal:
            base = min(base + 8, 100)

    for keyword in ["declining", "layoff", "restructur", "bankrupt", "shutdown"]:
        if keyword in signal:
            base = max(base - 20, 20)

    return base


def _cache_intel(company_name: str, intel: dict) -> None:
    cid = hashlib.md5(company_name.lower().encode()).hexdigest()[:12]
    with get_connection() as conn:
        conn.execute("""
            INSERT OR REPLACE INTO companies
                (id, name, domain, industry, funding_stage, growth_score,
                 health_score, news_sentiment, notes, watchlist)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            cid, intel["name"], intel.get("domain", ""),
            intel.get("industry", ""), intel.get("funding_stage", ""),
            intel.get("growth_score", 60), intel.get("health_score", 70),
            intel.get("news_sentiment", "neutral"), intel.get("notes", ""),
            int(intel.get("watchlist", False))
        ))


def score_company_health(company_name: str) -> int:
    """Return 0-100 composite health score for a company."""
    intel = get_company_intel(company_name)
    score = intel.get("health_score") or 70
    if intel.get("watchlist"):
        score = min(score + 5, 100)
    return score


def refresh_company_intel(company_name: str) -> dict:
    """Force-refresh company intel, bypassing cache."""
    cid = hashlib.md5(company_name.lower().encode()).hexdigest()[:12]
    with get_connection() as conn:
        conn.execute("DELETE FROM companies WHERE id=?", (cid,))
    return get_company_intel(company_name)
