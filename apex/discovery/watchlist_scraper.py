"""
Direct career page scraper for watchlist companies.
Scrapes Anduril, SpaceX, Booz Allen, Leidos, SAIC, and other priority companies directly.
Less competition — these jobs often don't appear on aggregators.
"""

import time
import random
import json
from pathlib import Path
from typing import Iterator
from apex.discovery.base import BaseJobScraper, is_clearance_required, is_remote

WATCHLIST_PATH = Path(__file__).parent.parent.parent / "config" / "watchlist.json"


class WatchlistScraper(BaseJobScraper):
    source_name = "direct_careers"

    def fetch_jobs(self) -> Iterator[dict]:
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            print("  [direct_careers] Playwright not installed.")
            return

        with open(WATCHLIST_PATH) as f:
            companies = json.load(f)["priority_companies"]

        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            context = browser.new_context(
                user_agent=(
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/124.0.0.0 Safari/537.36"
                )
            )
            page = context.new_page()

            for company in companies:
                careers_url = company.get("careers_url")
                if not careers_url:
                    continue
                try:
                    for job in self._scrape_careers_page(page, company, careers_url):
                        yield job
                    time.sleep(random.uniform(2, 5))
                except Exception as e:
                    print(f"  [direct_careers] Error scraping {company['name']}: {e}")

            browser.close()

    def _scrape_careers_page(self, page, company: dict, url: str) -> Iterator[dict]:
        page.goto(url, wait_until="domcontentloaded", timeout=60000)
        time.sleep(random.uniform(2, 3))

        # Generic job listing selectors (covers most ATS systems)
        selectors = [
            "[data-qa='job-title']",           # Lever
            ".posting-title h5",                # Lever alt
            ".job-title",                       # Greenhouse
            "tr.job-post td:first-child",       # Workday-style
            ".careers-job-item",                # Custom
            "h3 a[href*='job'], h4 a[href*='job']",  # Generic
            "li a[href*='careers'], li a[href*='jobs']",  # Generic links
        ]

        found = []
        for selector in selectors:
            elements = page.query_selector_all(selector)
            if elements:
                found = elements
                break

        if not found:
            # Fallback: grab all links containing "job" or "position"
            found = page.query_selector_all("a[href*='job'], a[href*='position'], a[href*='role']")

        seen_titles = set()
        for el in found[:20]:
            try:
                title = el.inner_text().strip()
                if not title or title in seen_titles or len(title) > 100:
                    continue
                seen_titles.add(title)

                # Filter for relevant roles
                title_lower = title.lower()
                relevant = any(kw in title_lower for kw in [
                    "data", "analyst", "analytics", "engineer", "intelligence",
                    "systems", "mechanical", "bi ", "sql", "tableau"
                ])
                if not relevant:
                    continue

                href = el.get_attribute("href") or ""
                job_url = href if href.startswith("http") else f"https://{company['domain']}{href}"

                yield {
                    "title": title,
                    "company": company["name"],
                    "location": company.get("location", ""),
                    "description": "",
                    "url": job_url,
                    "requires_clearance": company.get("clearance_required", False),
                    "remote": is_remote(company.get("location", "")),
                    "salary_min": None,
                    "salary_max": None,
                    "salary_text": "",
                }
            except Exception:
                continue


def run_all_scrapers(sources: dict | None = None) -> dict:
    """Run all enabled discovery scrapers and return counts."""
    from apex.discovery.indeed import IndeedScraper
    from apex.discovery.usajobs import USAJobsScraper
    from apex.discovery.clearance_jobs import ClearanceJobsScraper
    from apex.discovery.linkedin import LinkedInScraper
    from apex.discovery.wellfound import WellfoundScraper
    from apex.discovery.hacker_news import HackerNewsScraper
    from apex.database import get_setting

    # WatchlistScraper is defined above in this same file — no import needed
    if sources is None:
        sources = {
            "indeed":         get_setting("sources.indeed", True),
            "usajobs":        get_setting("sources.usajobs", True),
            "clearance_jobs": get_setting("sources.clearance_jobs", True),
            "linkedin":       get_setting("sources.linkedin", True),
            "wellfound":      get_setting("sources.wellfound", True),
            "hacker_news":    get_setting("sources.hacker_news", True),
            "direct_careers": get_setting("sources.direct_careers", True),
        }

    scraper_map = {
        "indeed":         IndeedScraper,
        "usajobs":        USAJobsScraper,
        "clearance_jobs": ClearanceJobsScraper,
        "linkedin":       LinkedInScraper,
        "wellfound":      WellfoundScraper,
        "hacker_news":    HackerNewsScraper,
        "direct_careers": WatchlistScraper,
    }

    totals = {}
    for name, cls in scraper_map.items():
        if sources.get(name, True):
            print(f"\n[discovery] Running {name}...")
            scraper = cls()
            jobs = scraper.run()
            totals[name] = len(jobs)
        else:
            print(f"[discovery] Skipping {name} (disabled)")
            totals[name] = 0

    return totals
