"""
LinkedIn Easy Apply automation.
Handles multi-step Easy Apply forms automatically.
"""

import os
import time
import random
import json
from pathlib import Path
from apex.automation.browser import (
    human_delay, fill_field, select_option, load_profile,
    get_standard_answers, screenshot_on_error
)
from apex.database import create_application, update_job_status

RESUME_DIR = Path(__file__).parent.parent.parent / "data" / "resumes"


def apply_linkedin_easy_apply(job: dict, cover_letter: str,
                               resume_variant: str = "defense_analytics") -> dict:
    """
    Submit a LinkedIn Easy Apply application.
    Returns {"success": bool, "method": "linkedin_easy_apply", "error": str|None}
    """
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        return {"success": False, "error": "Playwright not installed"}

    email = os.environ.get("LINKEDIN_EMAIL")
    password = os.environ.get("LINKEDIN_PASSWORD")
    if not email or not password:
        return {"success": False, "error": "LinkedIn credentials not set"}

    resume_path = RESUME_DIR / f"{resume_variant}.pdf"
    if not resume_path.exists():
        # Fall back to any available resume
        pdfs = list(RESUME_DIR.glob("*.pdf"))
        if pdfs:
            resume_path = pdfs[0]
        else:
            return {"success": False, "error": "No resume PDF found in data/resumes/"}

    profile = load_profile()
    answers = get_standard_answers(profile)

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

        try:
            # Login
            page.goto("https://www.linkedin.com/login", wait_until="networkidle")
            human_delay(1, 2)
            page.fill("#username", email)
            page.fill("#password", password)
            page.click('button[type="submit"]')
            page.wait_for_load_state("networkidle")
            human_delay(2, 4)

            if "challenge" in page.url or "checkpoint" in page.url:
                browser.close()
                return {"success": False, "error": "LinkedIn verification challenge — manual login required"}

            # Navigate to job
            page.goto(job["url"], wait_until="networkidle")
            human_delay(2, 3)

            # Click Easy Apply button
            easy_apply_btn = page.query_selector(
                "button.jobs-apply-button, .jobs-s-apply button, [aria-label*='Easy Apply']"
            )
            if not easy_apply_btn:
                browser.close()
                return {"success": False, "error": "No Easy Apply button found"}

            easy_apply_btn.click()
            human_delay(1.5, 3)

            # Walk through the multi-step form
            max_steps = 10
            for step in range(max_steps):
                result = _handle_form_step(page, answers, cover_letter, resume_path)

                if result == "submitted":
                    break
                elif result == "error":
                    screenshot_on_error(page, f"linkedin_{job['id']}_step{step}")
                    browser.close()
                    return {"success": False, "error": f"Form error at step {step}"}

                # Click Next or Review
                next_btn = page.query_selector(
                    "button[aria-label='Continue to next step'], "
                    "button[aria-label='Review your application'], "
                    "button.artdeco-button--primary"
                )
                if next_btn and "submit" not in (next_btn.inner_text() or "").lower():
                    next_btn.click()
                    human_delay(1, 2)
                elif next_btn and "submit" in (next_btn.inner_text() or "").lower():
                    next_btn.click()
                    human_delay(2, 3)
                    break
                else:
                    break

            browser.close()
            return {"success": True, "method": "linkedin_easy_apply"}

        except Exception as e:
            screenshot_on_error(page, f"linkedin_{job.get('id', 'unknown')}")
            browser.close()
            return {"success": False, "error": str(e)}


def _handle_form_step(page, answers: dict, cover_letter: str, resume_path: Path) -> str:
    """Handle a single Easy Apply form step. Returns 'continue'|'submitted'|'error'."""
    human_delay(0.5, 1)

    # Upload resume if file input present
    file_inputs = page.query_selector_all("input[type='file']")
    for fi in file_inputs:
        try:
            fi.set_input_files(str(resume_path))
            human_delay(1, 2)
        except Exception:
            pass

    # Fill phone
    fill_field(page, [
        "input[id*='phoneNumber']", "input[name*='phone']", "input[placeholder*='Phone']"
    ], answers["phone"])

    # Fill city/location
    fill_field(page, [
        "input[id*='city']", "input[name*='location']", "input[placeholder*='City']"
    ], answers["location"])

    # Work authorization (Yes/No radios)
    _handle_yes_no(page, "authorized", True)
    _handle_yes_no(page, "sponsorship", False)
    _handle_yes_no(page, "visa", False)

    # Years of experience fields
    exp_inputs = page.query_selector_all(
        "input[id*='years'], input[name*='experience'], input[placeholder*='years']"
    )
    for inp in exp_inputs:
        try:
            if inp.is_visible():
                inp.fill("4")
                human_delay(0.2, 0.5)
        except Exception:
            pass

    # Salary fields
    salary_inputs = page.query_selector_all(
        "input[id*='salary'], input[name*='salary'], input[placeholder*='salary']"
    )
    for inp in salary_inputs:
        try:
            if inp.is_visible():
                inp.fill("175000")
                human_delay(0.2, 0.5)
        except Exception:
            pass

    # Cover letter textarea
    cover_areas = page.query_selector_all(
        "textarea[id*='cover'], textarea[name*='cover'], "
        "textarea[placeholder*='cover letter'], textarea[placeholder*='message']"
    )
    for area in cover_areas:
        try:
            if area.is_visible():
                area.fill(cover_letter[:2000])
                human_delay(0.5, 1)
        except Exception:
            pass

    # Check if on submission confirmation page
    confirmation = page.query_selector(".artdeco-inline-feedback--success, .jobs-post-enroll-form__submitted")
    if confirmation:
        return "submitted"

    return "continue"


def _handle_yes_no(page, keyword: str, answer_yes: bool) -> None:
    """Handle Yes/No radio buttons related to a keyword."""
    try:
        labels = page.query_selector_all("label")
        for label in labels:
            label_text = (label.inner_text() or "").lower()
            if keyword.lower() in label_text:
                radio_for = label.get_attribute("for")
                if radio_for:
                    radio = page.query_selector(f"#{radio_for}")
                    if radio:
                        radio_value = (radio.get_attribute("value") or "").lower()
                        if answer_yes and radio_value in ("yes", "true", "1"):
                            radio.click()
                            human_delay(0.2, 0.5)
                        elif not answer_yes and radio_value in ("no", "false", "0"):
                            radio.click()
                            human_delay(0.2, 0.5)
    except Exception:
        pass
