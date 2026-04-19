"""
Wellfound (formerly AngelList Talent) scraper.
Best source for well-funded startups — Anduril, Shield AI etc. list here.
"""

import time
import random
from typing import Iterator
from apex.discovery.base import BaseJobScraper, extract_salary, is_clearance_required, is_remote

SEARCH_QUERIES = [
    "data-analyst",
    "analytics-engineer",
    "data-engineer",
    "mechanical-engineer",
]

LOCATIONS = ["los-angeles", "remote"]
BASE_URL = "https://wellfound.com"


class WellfoundScraper(BaseJobScraper):
    source_name = "wellfound"

    def fetch_jobs(self) -> Iterator[dict]:
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            print("  [wellfound] Playwright not installed.")
            return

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

            for role in SEARCH_QUERIES:
                for location in LOCATIONS:
                    try:
                        url = f"{BASE_URL}/role/{role}?location_slug={location}"
                        page.goto(url, wait_until="networkidle")
                        time.sleep(random.uniform(2, 4))

                        # Scroll to load more
                        for _ in range(2):
                            page.keyboard.press("End")
                            time.sleep(random.uniform(1, 2))

                        cards = page.query_selector_all("[data-test='StartupResult'], .styles_component__")
                        for card in cards[:15]:
                            job = self._parse_card(card)
                            if job:
                                yield job

                        time.sleep(random.uniform(2, 4))
                    except Exception as e:
                        print(f"  [wellfound] Error for {role}/{location}: {e}")

            browser.close()

    def _parse_card(self, card) -> dict | None:
        try:
            title_el = card.query_selector("a[href*='/jobs/'] span, .role-name")
            title = title_el.inner_text().strip() if title_el else ""

            company_el = card.query_selector(".company-name, h2, .styles_companyName__")
            company = company_el.inner_text().strip() if company_el else ""

            location_el = card.query_selector(".location, .styles_location__")
            location = location_el.inner_text().strip() if location_el else ""

            salary_el = card.query_selector(".compensation, .salary, .styles_compensation__")
            sal_text = salary_el.inner_text().strip() if salary_el else ""
            sal_min, sal_max, sal_raw = extract_salary(sal_text)

            link_el = card.query_selector("a[href*='/jobs/']")
            url = ""
            if link_el:
                href = link_el.get_attribute("href") or ""
                url = f"{BASE_URL}{href}" if not href.startswith("http") else href

            if not title or not company:
                return None

            return {
                "title": title,
                "company": company,
                "location": location or "Remote",
                "salary_min": sal_min,
                "salary_max": sal_max,
                "salary_text": sal_raw,
                "description": "",
                "url": url,
                "requires_clearance": is_clearance_required(f"{title} {company}"),
                "remote": is_remote(location),
            }
        except Exception:
            return None
