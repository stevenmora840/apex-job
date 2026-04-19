"""
USAJOBS.gov scraper — uses their free public API.
No auth required. Federal government + contractor positions.
High signal for cleared candidates.
"""

import httpx
import time
from typing import Iterator
from apex.discovery.base import BaseJobScraper, is_clearance_required, is_remote

USAJOBS_API = "https://data.usajobs.gov/api/Search"

# USAJobs requires a User-Agent email header
USAJOBS_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Host": "data.usajobs.gov",
    "Accept": "application/json",
    "Accept-Language": "en-US,en;q=0.9",
    "Referer": "https://www.usajobs.gov/",
}

SEARCH_QUERIES = [
    {"Keyword": "Data Analyst", "LocationName": "Los Angeles, CA", "Radius": "75"},
    {"Keyword": "Senior Data Analyst", "LocationName": "Los Angeles, CA", "Radius": "75"},
    {"Keyword": "Analytics Engineer", "LocationName": "Los Angeles, CA", "Radius": "75"},
    {"Keyword": "Intelligence Analyst", "LocationName": "Los Angeles, CA", "Radius": "75"},
    {"Keyword": "Data Analyst", "RemoteIndicator": "True"},
    {"Keyword": "Systems Analyst defense", "LocationName": "Los Angeles, CA"},
    {"Keyword": "Mechanical Engineer GS", "LocationName": "Los Angeles, CA", "Radius": "75"},
]


class USAJobsScraper(BaseJobScraper):
    source_name = "usajobs"

    def fetch_jobs(self) -> Iterator[dict]:
        client = httpx.Client(headers=USAJOBS_HEADERS, timeout=20)
        for query in SEARCH_QUERIES:
            params = {**query, "ResultsPerPage": "25", "SortField": "OpenDate", "SortDirection": "Desc"}
            try:
                resp = client.get(USAJOBS_API, params=params)
                resp.raise_for_status()
                data = resp.json()
                items = data.get("SearchResult", {}).get("SearchResultItems", [])
                for item in items:
                    job = self._parse_item(item)
                    if job:
                        yield job
                time.sleep(1)
            except Exception as e:
                print(f"  [usajobs] Error: {e}")
        client.close()

    def _parse_item(self, item: dict) -> dict | None:
        matched = item.get("MatchedObjectDescriptor", {})
        if not matched:
            return None

        title = matched.get("PositionTitle", "")
        org = matched.get("OrganizationName", "")
        dept = matched.get("DepartmentName", "")
        company = f"{org} - {dept}" if dept and dept != org else org

        locations = matched.get("PositionLocation", [])
        location = locations[0].get("LocationName", "") if locations else ""

        salary_range = matched.get("PositionRemuneration", [{}])[0]
        sal_min = None
        sal_max = None
        sal_text = ""
        if salary_range:
            try:
                sal_min = int(float(salary_range.get("MinimumRange", 0)))
                sal_max = int(float(salary_range.get("MaximumRange", 0)))
                sal_text = f"${sal_min:,} - ${sal_max:,}"
            except Exception:
                pass

        description = matched.get("UserArea", {}).get("Details", {}).get("JobSummary", "")
        url = matched.get("PositionURI", "")
        posted = matched.get("PublicationStartDate", "")

        # Check for clearance requirement in qualifications
        qualifications = matched.get("UserArea", {}).get("Details", {}).get(
            "Requirements", ""
        )
        full_text = f"{title} {description} {qualifications}"

        return {
            "title": title,
            "company": company,
            "location": location,
            "salary_min": sal_min,
            "salary_max": sal_max,
            "salary_text": sal_text,
            "description": f"{description}\n\n{qualifications}"[:5000],
            "url": url,
            "posted_date": posted,
            "requires_clearance": is_clearance_required(full_text),
            "remote": is_remote(location, description),
        }
