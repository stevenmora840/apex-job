"""
Playwright browser helpers — shared utilities for all application automation.
Handles human-like delays, stealth behaviors, and form filling.
"""

import time
import random
import json
from pathlib import Path

PROFILE_PATH = Path(__file__).parent.parent.parent / "config" / "profile.json"


def human_delay(min_s: float = 0.5, max_s: float = 2.0) -> None:
    time.sleep(random.uniform(min_s, max_s))


def slow_type(page, selector: str, text: str, delay_range=(0.05, 0.15)) -> None:
    """Type text with human-like character delays."""
    page.click(selector)
    for char in text:
        page.type(selector, char)
        time.sleep(random.uniform(*delay_range))


def fill_field(page, selectors: list[str], value: str) -> bool:
    """Try multiple selectors to fill a form field. Returns True if filled."""
    for sel in selectors:
        try:
            el = page.query_selector(sel)
            if el and el.is_visible():
                el.fill(value)
                human_delay(0.2, 0.5)
                return True
        except Exception:
            continue
    return False


def select_option(page, selectors: list[str], value: str) -> bool:
    """Try to select a dropdown option."""
    for sel in selectors:
        try:
            el = page.query_selector(sel)
            if el and el.is_visible():
                el.select_option(label=value)
                human_delay(0.2, 0.5)
                return True
        except Exception:
            continue
    return False


def load_profile() -> dict:
    with open(PROFILE_PATH) as f:
        return json.load(f)


def get_standard_answers(profile: dict) -> dict:
    """Standard answers for common application form fields."""
    return {
        "first_name": profile["personal"]["name"].split()[0],
        "last_name": " ".join(profile["personal"]["name"].split()[1:]),
        "full_name": profile["personal"]["name"],
        "email": profile["personal"]["email"],
        "phone": profile["personal"]["phone"],
        "location": profile["personal"]["location"],
        "linkedin": profile["personal"]["linkedin"],
        "work_auth_us": "Yes",
        "sponsorship_required": "No",
        "clearance": profile["clearance"]["level"],
        "clearance_active": "Yes",
        "years_experience": "4",
        "salary_expectation": "175000",
        "available_to_start": "2 weeks",
        "willing_to_relocate": "No",
        "spanish_fluent": "Yes",
    }


def screenshot_on_error(page, label: str) -> None:
    """Save a screenshot for debugging when automation fails."""
    try:
        path = Path(__file__).parent.parent.parent / "data" / f"error_{label}.png"
        page.screenshot(path=str(path))
        print(f"  [automation] Screenshot saved: {path}")
    except Exception:
        pass
