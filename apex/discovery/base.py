"""
Base scraper class. All job board scrapers inherit from this.
"""

import re
import httpx
from abc import ABC, abstractmethod
from typing import Iterator


HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "en-US,en;q=0.9",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
}

CLEARANCE_KEYWORDS = {
    "secret clearance", "ts/sci", "top secret", "security clearance",
    "dod clearance", "active clearance", "clearance required",
    "secret required", "ts clearance", "cleared"
}

REMOTE_KEYWORDS = {"remote", "work from home", "wfh", "fully remote", "distributed"}

SALARY_PATTERN = re.compile(
    r"\$\s*([\d,]+)\s*(?:k)?\s*(?:[-–—]|to)\s*\$?\s*([\d,]+)\s*(?:k)?",
    re.IGNORECASE
)


def extract_salary(text: str) -> tuple[int | None, int | None, str]:
    """Return (min, max, raw_text) from salary text."""
    if not text:
        return None, None, ""
    match = SALARY_PATTERN.search(text)
    if not match:
        return None, None, text
    lo = int(match.group(1).replace(",", ""))
    hi = int(match.group(2).replace(",", ""))
    # Handle "k" notation
    if lo < 1000:
        lo *= 1000
    if hi < 1000:
        hi *= 1000
    return lo, hi, text


def is_clearance_required(text: str) -> bool:
    text_lower = text.lower()
    return any(kw in text_lower for kw in CLEARANCE_KEYWORDS)


def is_remote(location: str, description: str = "") -> bool:
    combined = f"{location} {description}".lower()
    return any(kw in combined for kw in REMOTE_KEYWORDS)


class BaseJobScraper(ABC):
    source_name: str = "unknown"

    def __init__(self):
        self.client = httpx.Client(headers=HEADERS, timeout=20, follow_redirects=True)

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.client.close()

    @abstractmethod
    def fetch_jobs(self) -> Iterator[dict]:
        """Yield raw job dicts from the source."""
        ...

    def run(self) -> list[dict]:
        """Fetch and normalize all jobs from this source."""
        from apex.database import upsert_job
        new_count = 0
        jobs = []
        for job in self.fetch_jobs():
            job["source"] = self.source_name
            is_new = upsert_job(job)
            if is_new:
                new_count += 1
                jobs.append(job)
        print(f"  [{self.source_name}] {new_count} new jobs")
        return jobs
