"""
Indeed Quick Apply automation.
Handles Indeed's native Quick Apply flow (not redirected external forms).
"""

import os
import time
import random
from pathlib import Path
from apex.automation.browser import (
    human_delay, fill_field, load_profile,
    get_standard_answers, screenshot_on_error
)

RESUME_DIR = Path(__file__).parent.parent.parent / "data" / "resumes"

INDEED_BASE = "https://www.indeed.com"


def apply_indeed(job: dict, cover_letter: str,
                 resume_variant: str = "defense_analytics") -> dict:
    """
    Submit an Indeed Quick Apply application.
    Returns {"success": bool, "method": "indeed_quick_apply", "error": str|None}
    """
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        return {"success": False, "error": "Playwright not installed"}

    email = os.environ.get("LINKEDIN_EMAIL")     # reuse credential pattern
    indeed_email = os.environ.get("INDEED_EMAIL") or email
    indeed_password = os.environ.get("INDEED_PASSWORD")

    if not indeed_email:
        return {"success": False, "error": "INDEED_EMAIL not set in .env"}

    resume_path = _get_resume_path(resume_variant)
    if not resume_path:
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
            viewport={"width": 1280, "height": 900},
        )
        page = context.new_page()

        try:
            # Navigate to job listing
            page.goto(job["url"], wait_until="networkidle", timeout=30000)
            human_delay(2, 3)

            # Look for "Apply now" or "Easily apply" button
            apply_btn = page.query_selector(
                "button[id*='apply'], "
                "button:has-text('Apply now'), "
                "a:has-text('Apply now'), "
                ".ia-IndeedApplyButton, "
                "[data-tn-element='apply-button']"
            )

            if not apply_btn:
                browser.close()
                return {"success": False, "error": "No Quick Apply button found — external application"}

            apply_btn.click()
            human_delay(2, 3)

            # Indeed may show a login prompt
            if "login" in page.url or page.query_selector("input[type='email'][id*='login']"):
                if indeed_password:
                    page.fill("input[type='email']", indeed_email)
                    human_delay(0.5, 1)
                    page.fill("input[type='password']", indeed_password)
                    human_delay(0.5, 1)
                    page.click("button[type='submit']")
                    page.wait_for_load_state("networkidle")
                    human_delay(2, 3)
                else:
                    browser.close()
                    return {"success": False, "error": "Indeed login required — set INDEED_EMAIL and INDEED_PASSWORD"}

            # Walk through multi-step form
            max_steps = 8
            for step in range(max_steps):
                step_result = _handle_indeed_step(page, answers, cover_letter, resume_path)

                if step_result == "submitted":
                    browser.close()
                    return {"success": True, "method": "indeed_quick_apply"}
                elif step_result == "error":
                    screenshot_on_error(page, f"indeed_{job.get('id','')}_step{step}")
                    browser.close()
                    return {"success": False, "error": f"Form error at step {step}"}

                # Click Continue / Next
                next_btn = _find_next_button(page)
                if next_btn:
                    btn_text = (next_btn.inner_text() or "").lower()
                    if "submit" in btn_text or "send" in btn_text:
                        next_btn.click()
                        human_delay(2, 4)
                        # Check confirmation
                        page_text = page.inner_text("body").lower()
                        if any(s in page_text for s in ["submitted", "thank you", "received"]):
                            browser.close()
                            return {"success": True, "method": "indeed_quick_apply"}
                        break
                    else:
                        next_btn.click()
                        human_delay(1.5, 2.5)
                else:
                    break

            browser.close()
            return {"success": True, "method": "indeed_quick_apply"}

        except Exception as e:
            screenshot_on_error(page, f"indeed_{job.get('id', 'unknown')}")
            browser.close()
            return {"success": False, "error": str(e)}


def _handle_indeed_step(page, answers: dict, cover_letter: str, resume_path: Path) -> str:
    """Handle a single step of Indeed's multi-step form."""
    human_delay(0.5, 1)

    # Upload resume if file input present
    file_inputs = page.query_selector_all("input[type='file']")
    for fi in file_inputs:
        try:
            fi.set_input_files(str(resume_path))
            human_delay(1, 2)
        except Exception:
            pass

    # Contact info fields
    fill_field(page, ["input[id*='input-applicant.name']", "input[name*='name']"], answers["full_name"])
    fill_field(page, ["input[id*='input-applicant.email']", "input[type='email']"], answers["email"])
    fill_field(page, ["input[id*='input-applicant.phoneNumber']", "input[type='tel']"], answers["phone"])
    fill_field(page, ["input[id*='input-applicant.city']", "input[placeholder*='City']"], "Bellflower")
    fill_field(page, ["input[id*='input-applicant.state']", "input[placeholder*='State']"], "CA")

    # Years of experience
    exp_inputs = page.query_selector_all(
        "input[id*='input-q-'], input[name*='years'], select[name*='experience']"
    )
    for inp in exp_inputs:
        try:
            if not inp.is_visible():
                continue
            placeholder = (inp.get_attribute("placeholder") or "").lower()
            label = (inp.get_attribute("aria-label") or "").lower()
            if any(kw in f"{placeholder} {label}" for kw in ["year", "experience"]):
                tag = inp.evaluate("el => el.tagName.toLowerCase()")
                if tag == "select":
                    # Find option closest to 4 years
                    _select_experience_option(inp)
                else:
                    inp.fill("4")
                human_delay(0.2, 0.5)
        except Exception:
            continue

    # Indeed qualification questions (Yes/No)
    _handle_indeed_qual_questions(page, answers)

    # Cover letter
    cl_areas = page.query_selector_all(
        "textarea[id*='cover-letter'], textarea[name*='cover'], "
        "textarea[placeholder*='cover letter'], textarea[placeholder*='message']"
    )
    for area in cl_areas:
        try:
            if area.is_visible():
                area.fill(cover_letter[:2000])
                human_delay(0.5, 1)
        except Exception:
            pass

    # Check for success confirmation
    page_text = page.inner_text("body").lower()
    if any(s in page_text for s in ["application submitted", "thank you for applying", "you've applied"]):
        return "submitted"

    return "continue"


def _handle_indeed_qual_questions(page, answers: dict) -> None:
    """Handle Indeed's pre-screening qualification questions."""
    # Dropdowns
    selects = page.query_selector_all("select")
    for sel in selects:
        try:
            label = (sel.get_attribute("aria-label") or "").lower()
            options = sel.query_selector_all("option")
            texts = [o.inner_text().lower() for o in options]

            if any(kw in label for kw in ["authorized", "work in"]):
                for i, t in enumerate(texts):
                    if "yes" in t:
                        options[i].evaluate("el => el.selected = true")
                        sel.dispatch_event("change")
                        break

            elif any(kw in label for kw in ["sponsor", "visa"]):
                for i, t in enumerate(texts):
                    if "no" in t:
                        options[i].evaluate("el => el.selected = true")
                        sel.dispatch_event("change")
                        break

        except Exception:
            continue

    # Radio buttons
    radio_groups = page.query_selector_all("[class*='ia-Questions'], .ia-Questionnaire-item")
    for group in radio_groups:
        try:
            q_text = (group.inner_text() or "").lower()
            radios = group.query_selector_all("input[type='radio']")
            if not radios:
                continue

            if any(kw in q_text for kw in ["authorized", "legally"]):
                _pick_radio(radios, prefer_yes=True)
            elif any(kw in q_text for kw in ["sponsor", "visa"]):
                _pick_radio(radios, prefer_yes=False)
            elif any(kw in q_text for kw in ["clearance", "secret"]):
                _pick_radio(radios, prefer_yes=True)  # You have clearance
            elif any(kw in q_text for kw in ["driver", "license"]):
                _pick_radio(radios, prefer_yes=True)
        except Exception:
            continue


def _pick_radio(radios, prefer_yes: bool) -> None:
    target = "yes" if prefer_yes else "no"
    for r in radios:
        val = (r.get_attribute("value") or r.get_attribute("aria-label") or "").lower()
        if target in val:
            try:
                r.check()
                human_delay(0.2, 0.4)
                return
            except Exception:
                pass
    # Fallback: first or last option
    try:
        idx = 0 if prefer_yes else -1
        radios[idx].check()
        human_delay(0.2, 0.4)
    except Exception:
        pass


def _select_experience_option(select_el) -> None:
    """Select the option closest to 4 years of experience."""
    options = select_el.query_selector_all("option")
    for opt in options:
        text = opt.inner_text().lower()
        if "4" in text or "3-5" in text or "3 to 5" in text or "4+" in text:
            opt.evaluate("el => el.selected = true")
            select_el.dispatch_event("change")
            return
    # Fallback: second option (usually "1-3 years" or similar, skip "< 1 year")
    if len(options) > 1:
        options[1].evaluate("el => el.selected = true")
        select_el.dispatch_event("change")


def _find_next_button(page):
    """Find the Next/Continue/Submit button on the current step."""
    for selector in [
        "button:has-text('Continue')",
        "button:has-text('Next')",
        "button:has-text('Submit your application')",
        "button:has-text('Submit')",
        "button[type='submit']",
        ".ia-continueButton",
        "[data-tn-element='continueButton']",
    ]:
        try:
            btn = page.query_selector(selector)
            if btn and btn.is_visible() and btn.is_enabled():
                return btn
        except Exception:
            continue
    return None


def _get_resume_path(variant: str) -> Path | None:
    path = RESUME_DIR / f"{variant}.pdf"
    if path.exists():
        return path
    pdfs = list(RESUME_DIR.glob("*.pdf"))
    return pdfs[0] if pdfs else None
