"""
ClearanceJobs.com scraper — Playwright-based.
Requires ClearanceJobs account credentials in .env
"""

import os
import time
import random
from typing import Iterator
from apex.discovery.base import BaseJobScraper, extract_salary, is_remote

SEARCH_QUERIES = [
    "data analyst",
    "analytics engineer",
    "senior data analyst",
    "intelligence analyst",
    "systems analyst",
    "data engineer",
    "mechanical engineer",
]

BASE_URL = "https://clearancejobs.com"


class ClearanceJobsScraper(BaseJobScraper):
    source_name = "clearancejobs"

    def fetch_jobs(self) -> Iterator[dict]:
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            print("  [clearancejobs] Playwright not installed. Run: pip install playwright && playwright install chromium")
            return

        email = os.environ.get("CLEARANCEJOBS_EMAIL")
        password = os.environ.get("CLEARANCEJOBS_PASSWORD")
        if not email or not password:
            print("  [clearancejobs] Missing credentials. Set CLEARANCEJOBS_EMAIL and CLEARANCEJOBS_PASSWORD in .env")
            return

        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            context = browser.new_context(
                user_agent=(
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/124.0.0.0 Safari/537.36"
                ),
                viewport={"width": 1280, "height": 900}
            )
            page = context.new_page()

            # Login
            try:
                page.goto(f"{BASE_URL}/login", wait_until="domcontentloaded", timeout=60000)
                time.sleep(random.uniform(1, 2))
                page.fill('input[name="email"], input[type="email"]', email, timeout=10000)
                page.fill('input[name="password"], input[type="password"]', password, timeout=10000)
                page.click('button[type="submit"]', timeout=10000)
                page.wait_for_load_state("domcontentloaded", timeout=60000)
                time.sleep(random.uniform(1.5, 3))
            except Exception as e:
                print(f"  [clearancejobs] Login failed: {e}")
                browser.close()
                return

            # Search for each query
            for query in SEARCH_QUERIES:
                try:
                    url = f"{BASE_URL}/jobs?q={query.replace(' ', '+')}&location=Los+Angeles+CA&radius=75"
                    page.goto(url, wait_until="domcontentloaded", timeout=60000)
                    time.sleep(random.uniform(2, 4))

                    # Collect job cards
                    cards = page.query_selector_all("[data-cy='job-card'], .job-listing, article.job")
                    for card in cards[:15]:
                        job = self._parse_card(card, page)
                        if job:
                            yield job
                    time.sleep(random.uniform(1.5, 3))
                except Exception as e:
                    print(f"  [clearancejobs] Error searching '{query}': {e}")

            browser.close()

    def _parse_card(self, card, page) -> dict | None:
        try:
            title_el = card.query_selector("h2, h3, .job-title, [data-cy='job-title']")
            title = title_el.inner_text().strip() if title_el else ""

            company_el = card.query_selector(".company, .employer, [data-cy='company']")
            company = company_el.inner_text().strip() if company_el else ""

            location_el = card.query_selector(".location, [data-cy='location']")
            location = location_el.inner_text().strip() if location_el else ""

            link_el = card.query_selector("a")
            url = ""
            if link_el:
                href = link_el.get_attribute("href") or ""
                url = href if href.startswith("http") else f"https://clearancejobs.com{href}"

            salary_el = card.query_selector(".salary, [data-cy='salary']")
            sal_text = salary_el.inner_text().strip() if salary_el else ""
            sal_min, sal_max, sal_raw = extract_salary(sal_text)

            if not title or not company:
                return None

            return {
                "title": title,
                "company": company,
                "location": location,
                "salary_min": sal_min,
                "salary_max": sal_max,
                "salary_text": sal_raw,
                "description": "",
                "url": url,
                "requires_clearance": True,  # ClearanceJobs always requires clearance
                "remote": is_remote(location),
            }
        except Exception:
            return None
