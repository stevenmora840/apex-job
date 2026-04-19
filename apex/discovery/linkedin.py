"""
LinkedIn Jobs scraper — Playwright-based with login.
Uses public job search + Easy Apply filter.
"""

import os
import time
import random
from typing import Iterator
from apex.discovery.base import BaseJobScraper, extract_salary, is_clearance_required, is_remote

SEARCH_QUERIES = [
    {"keywords": "Senior Data Analyst", "location": "Los Angeles, CA", "f_WT": "2"},  # Remote
    {"keywords": "Senior Data Analyst", "location": "Los Angeles Metropolitan Area"},
    {"keywords": "Analytics Engineer SQL Tableau", "location": "Los Angeles, CA"},
    {"keywords": "Data Engineer SQL", "location": "Los Angeles, CA"},
    {"keywords": "BI Engineer", "location": "Los Angeles, CA"},
    {"keywords": "Intelligence Analyst clearance", "location": "Los Angeles, CA"},
    {"keywords": "Systems Analyst defense", "location": "Los Angeles, CA"},
    {"keywords": "Mechanical Engineer aerospace", "location": "Los Angeles, CA"},
    {"keywords": "Senior Data Analyst", "location": "United States", "f_WT": "2"},
]

BASE_URL = "https://www.linkedin.com"


class LinkedInScraper(BaseJobScraper):
    source_name = "linkedin"

    def fetch_jobs(self) -> Iterator[dict]:
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            print("  [linkedin] Playwright not installed.")
            return

        email = os.environ.get("LINKEDIN_EMAIL")
        password = os.environ.get("LINKEDIN_PASSWORD")
        if not email or not password:
            print("  [linkedin] Missing LINKEDIN_EMAIL / LINKEDIN_PASSWORD in .env")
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
                time.sleep(random.uniform(1.5, 2.5))
                page.fill('#username', email, timeout=10000)
                page.fill('#password', password, timeout=10000)
                page.click('button[type="submit"]', timeout=10000)
                page.wait_for_load_state("domcontentloaded", timeout=60000)
                time.sleep(random.uniform(3, 5))

                # Check for verification challenge
                if "challenge" in page.url or "checkpoint" in page.url:
                    print("  [linkedin] Manual verification required. Check your email/phone.")
                    browser.close()
                    return
            except Exception as e:
                print(f"  [linkedin] Login failed: {e}")
                browser.close()
                return

            for query in SEARCH_QUERIES:
                try:
                    params = "&".join(f"{k}={v}" for k, v in query.items())
                    url = f"{BASE_URL}/jobs/search/?{params}&sortBy=DD"
                    page.goto(url, wait_until="domcontentloaded", timeout=60000)
                    time.sleep(random.uniform(2, 4))

                    # Scroll to load more results
                    for _ in range(3):
                        page.keyboard.press("End")
                        time.sleep(random.uniform(1, 2))

                    job_cards = page.query_selector_all(".job-card-container, .jobs-search-results__list-item")
                    for card in job_cards[:20]:
                        job = self._parse_card(card, page)
                        if job:
                            yield job
                        time.sleep(random.uniform(0.5, 1.5))

                    time.sleep(random.uniform(3, 6))
                except Exception as e:
                    print(f"  [linkedin] Error searching '{query.get('keywords')}': {e}")

            browser.close()

    def _parse_card(self, card, page) -> dict | None:
        try:
            title_el = card.query_selector(".job-card-list__title, .job-card-container__link strong")
            title = title_el.inner_text().strip() if title_el else ""

            company_el = card.query_selector(".job-card-container__company-name, .artdeco-entity-lockup__subtitle span")
            company = company_el.inner_text().strip() if company_el else ""

            location_el = card.query_selector(".job-card-container__metadata-item, .artdeco-entity-lockup__caption li")
            location = location_el.inner_text().strip() if location_el else ""

            link_el = card.query_selector("a.job-card-container__link, a.job-card-list__title")
            url = ""
            if link_el:
                href = link_el.get_attribute("href") or ""
                url = href if href.startswith("http") else f"{BASE_URL}{href.split('?')[0]}"

            # Try to get Easy Apply badge
            easy_apply = bool(card.query_selector(".job-card-container__apply-method"))

            if not title:
                return None

            return {
                "title": title,
                "company": company or "Unknown",
                "location": location,
                "salary_min": None,
                "salary_max": None,
                "salary_text": "",
                "description": "",
                "url": url,
                "requires_clearance": is_clearance_required(f"{title} {location}"),
                "remote": is_remote(location),
                "easy_apply": easy_apply,
            }
        except Exception:
            return None


class LinkedInDetailFetcher:
    """Fetch full job description for LinkedIn jobs missing descriptions."""

    def __init__(self, page):
        self.page = page

    def fetch_description(self, job_url: str) -> str:
        try:
            self.page.goto(job_url, wait_until="networkidle")
            time.sleep(random.uniform(1.5, 3))
            desc_el = self.page.query_selector(".jobs-description, .job-view-layout")
            if desc_el:
                return desc_el.inner_text()[:5000]
        except Exception:
            pass
        return ""
