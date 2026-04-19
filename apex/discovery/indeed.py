"""
Indeed scraper — uses RSS feeds (no auth required).
Most reliable source for high volume.
"""

import re
import feedparser
import time
from urllib.parse import urlencode
from typing import Iterator
from apex.discovery.base import (
    BaseJobScraper, extract_salary, is_clearance_required, is_remote
)

INDEED_RSS = "https://www.indeed.com/rss"

SEARCH_QUERIES = [
    # Data analyst queries
    {"q": "Senior Data Analyst", "l": "Los Angeles, CA", "radius": "50"},
    {"q": "Analytics Engineer", "l": "Los Angeles, CA", "radius": "50"},
    {"q": "BI Engineer SQL Tableau", "l": "Los Angeles, CA", "radius": "50"},
    {"q": "Data Engineer SQL", "l": "Los Angeles, CA", "radius": "50"},
    # Defense / clearance specific
    {"q": "Data Analyst Secret Clearance", "l": "Los Angeles, CA", "radius": "75"},
    {"q": "Intelligence Analyst clearance", "l": "Los Angeles, CA", "radius": "75"},
    {"q": "Systems Analyst defense", "l": "Los Angeles, CA", "radius": "75"},
    # Remote
    {"q": "Senior Data Analyst remote", "l": "Remote", "radius": ""},
    {"q": "Analytics Engineer remote", "l": "Remote", "radius": ""},
    # Engineering
    {"q": "Mechanical Engineer aerospace", "l": "Los Angeles, CA", "radius": "50"},
    {"q": "Systems Engineer defense clearance", "l": "Los Angeles, CA", "radius": "75"},
]


class IndeedScraper(BaseJobScraper):
    source_name = "indeed"

    def fetch_jobs(self) -> Iterator[dict]:
        for query in SEARCH_QUERIES:
            params = {"q": query["q"], "l": query["l"], "sort": "date"}
            if query.get("radius"):
                params["radius"] = query["radius"]

            url = INDEED_RSS + "?" + urlencode(params)
            try:
                feed = feedparser.parse(url)
                for entry in feed.entries:
                    yield self._parse_entry(entry)
                time.sleep(1.5)
            except Exception as e:
                print(f"  [indeed] Error fetching '{query['q']}': {e}")

    def _parse_entry(self, entry) -> dict:
        title = getattr(entry, "title", "")
        company = ""
        location = ""

        # Indeed RSS puts "company - location" in the author field or title
        # Title format: "Job Title - Company Name"
        if " - " in title:
            parts = title.rsplit(" - ", 1)
            title = parts[0].strip()
            company = parts[1].strip() if len(parts) > 1 else ""

        summary = getattr(entry, "summary", "") or ""

        # Try to parse location from summary
        loc_match = None
        for line in summary.replace("<br>", "\n").replace("<br/>", "\n").split("\n"):
            line = line.strip()
            if "," in line and len(line) < 60 and not any(
                c in line for c in ["$", "http", "years", "experience"]
            ):
                location = line
                break

        sal_text = ""
        if "$" in summary:
            for chunk in summary.split():
                if "$" in chunk:
                    sal_text = chunk
                    break

        sal_min, sal_max, sal_raw = extract_salary(sal_text)

        description = re.sub(r"<[^>]+>", " ", summary)

        return {
            "title": title,
            "company": company or "Unknown",
            "location": location or query_location_fallback(getattr(entry, "link", "")),
            "salary_min": sal_min,
            "salary_max": sal_max,
            "salary_text": sal_raw,
            "description": description[:5000],
            "url": getattr(entry, "link", ""),
            "posted_date": getattr(entry, "published", ""),
            "requires_clearance": is_clearance_required(f"{title} {description}"),
            "remote": is_remote(location, description),
        }


def query_location_fallback(url: str) -> str:
    """Extract location hint from Indeed URL if present."""
    if "l=Remote" in url or "l=remote" in url:
        return "Remote"
    if "l=Los+Angeles" in url or "l=Los%20Angeles" in url:
        return "Los Angeles, CA"
    return ""
