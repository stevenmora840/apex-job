"""
Hacker News "Who's Hiring" thread scraper.
Parses the monthly HN hiring thread — high signal for tech/startup roles.
"""

import re
import httpx
import time
from typing import Iterator
from datetime import datetime
from apex.discovery.base import BaseJobScraper, extract_salary, is_clearance_required, is_remote

HN_API = "https://hacker-news.firebaseio.com/v0"

# Keywords that signal relevance for Steven's profile
RELEVANT_KEYWORDS = [
    "data analyst", "analytics engineer", "data engineer", "bi engineer",
    "tableau", "sql", "intelligence analyst", "defense", "clearance",
    "mechanical engineer", "systems engineer", "business intelligence",
    "data platform", "analytics"
]

LA_KEYWORDS = ["los angeles", "la,", "remote", "anywhere", "worldwide"]


class HackerNewsScraper(BaseJobScraper):
    source_name = "hacker_news"

    def fetch_jobs(self) -> Iterator[dict]:
        story_id = self._find_who_is_hiring_thread()
        if not story_id:
            print("  [hacker_news] Could not find 'Who is Hiring' thread")
            return

        comments = self._get_comments(story_id)
        for comment in comments:
            job = self._parse_comment(comment)
            if job:
                yield job

    def _find_who_is_hiring_thread(self) -> int | None:
        """Find the most recent 'Ask HN: Who is hiring?' story."""
        month = datetime.now().strftime("%B %Y")
        try:
            # Search via Algolia HN API
            resp = self.client.get(
                "https://hn.algolia.com/api/v1/search",
                params={
                    "query": f"Ask HN: Who is hiring? ({month})",
                    "tags": "story,ask_hn",
                    "hitsPerPage": 5
                }
            )
            hits = resp.json().get("hits", [])
            for hit in hits:
                if "who is hiring" in hit.get("title", "").lower():
                    return int(hit["objectID"])
        except Exception as e:
            print(f"  [hacker_news] Search error: {e}")
        return None

    def _get_comments(self, story_id: int) -> list[dict]:
        try:
            resp = self.client.get(f"{HN_API}/item/{story_id}.json")
            story = resp.json()
            kid_ids = story.get("kids", [])[:200]  # Top 200 comments

            comments = []
            for kid_id in kid_ids:
                try:
                    r = self.client.get(f"{HN_API}/item/{kid_id}.json")
                    comment = r.json()
                    if comment and not comment.get("deleted") and comment.get("text"):
                        comments.append(comment)
                    time.sleep(0.1)
                except Exception:
                    continue
            return comments
        except Exception as e:
            print(f"  [hacker_news] Comment fetch error: {e}")
            return []

    def _parse_comment(self, comment: dict) -> dict | None:
        text = comment.get("text", "")
        if not text:
            return None

        # Strip HTML
        clean = re.sub(r"<[^>]+>", " ", text).lower()

        # Check relevance
        if not any(kw in clean for kw in RELEVANT_KEYWORDS):
            return None

        # Check location (LA or remote)
        if not any(kw in clean for kw in LA_KEYWORDS):
            return None

        # Extract company name (usually first word/phrase before | or -)
        lines = text.replace("<p>", "\n").split("\n")
        first_line = re.sub(r"<[^>]+>", "", lines[0]).strip() if lines else ""

        # Try to extract company | role | location pattern
        parts = re.split(r"\s*[|/]\s*", first_line, maxsplit=3)
        company = parts[0].strip()[:60] if parts else "Unknown"
        title = parts[1].strip()[:80] if len(parts) > 1 else "See listing"
        location = parts[2].strip()[:60] if len(parts) > 2 else "Remote"

        # Skip if company name looks like a full sentence
        if len(company.split()) > 5 or not company:
            return None

        # Extract salary if mentioned
        sal_min, sal_max, sal_text = extract_salary(clean)

        url = f"https://news.ycombinator.com/item?id={comment['id']}"

        return {
            "title": title or "Data/Engineering Role",
            "company": company,
            "location": location,
            "salary_min": sal_min,
            "salary_max": sal_max,
            "salary_text": sal_text,
            "description": re.sub(r"<[^>]+>", " ", text)[:3000],
            "url": url,
            "requires_clearance": is_clearance_required(clean),
            "remote": is_remote(location, clean),
        }
