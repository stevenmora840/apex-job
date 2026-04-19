"""
Lever ATS application automation.

Covers URL patterns:
  https://jobs.lever.co/[company]/[uuid]
  https://jobs.lever.co/[company]/[uuid]/apply

Lever has the most consistent form structure of any ATS —
the same HTML structure is used across every company.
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

# Lever uses consistent name attributes across all companies
LEVER_SELECTORS = {
    "name":       ["input[name='name']",      "input[placeholder*='Full name']"],
    "email":      ["input[name='email']",     "input[type='email']"],
    "phone":      ["input[name='phone']",     "input[placeholder*='Phone']"],
    "org":        ["input[name='org']",       "input[placeholder*='Current company']"],
    "linkedin":   ["input[name='urls[LinkedIn]']", "input[placeholder*='LinkedIn']",
                   "input[id*='linkedin']"],
    "github":     ["input[name='urls[GitHub]']",   "input[placeholder*='GitHub']"],
    "portfolio":  ["input[name='urls[Portfolio]']", "input[placeholder*='Portfolio']"],
    "comments":   ["textarea[name='comments']", "textarea[placeholder*='cover letter']",
                   "textarea[placeholder*='additional information']"],
    "resume":     ["input[type='file']"],
}


def apply_lever(job: dict, cover_letter: str,
                resume_variant: str = "defense_analytics") -> dict:
    """
    Submit a Lever application.
    Returns {"success": bool, "method": "lever", "error": str|None}
    """
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        return {"success": False, "error": "Playwright not installed"}

    resume_path = _get_resume_path(resume_variant)
    if not resume_path:
        return {"success": False, "error": "No resume PDF found in data/resumes/"}

    profile = load_profile()
    answers = get_standard_answers(profile)
    apply_url = _ensure_apply_url(job["url"])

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
            page.goto(apply_url, wait_until="networkidle", timeout=30000)
            human_delay(2, 3)

            # ── Standard fields ───────────────────────────────────────────
            fill_field(page, LEVER_SELECTORS["name"], answers["full_name"])
            fill_field(page, LEVER_SELECTORS["email"], answers["email"])
            fill_field(page, LEVER_SELECTORS["phone"], answers["phone"])
            fill_field(page, LEVER_SELECTORS["org"], "NAVSEA")

            # ── URLs ──────────────────────────────────────────────────────
            fill_field(page, LEVER_SELECTORS["linkedin"], profile["personal"]["linkedin"])
            fill_field(page, LEVER_SELECTORS["github"], profile["personal"]["linkedin"])  # fallback
            fill_field(page, LEVER_SELECTORS["portfolio"], profile["personal"]["linkedin"])

            # ── Resume upload ─────────────────────────────────────────────
            _upload_resume(page, resume_path)

            # ── Cover letter / comments ───────────────────────────────────
            fill_field(page, LEVER_SELECTORS["comments"], cover_letter[:3000])

            # ── Custom questions ──────────────────────────────────────────
            _handle_custom_questions(page, answers)

            # ── Submit ────────────────────────────────────────────────────
            result = _submit(page, job)
            browser.close()
            return result

        except Exception as e:
            screenshot_on_error(page, f"lever_{job.get('id', 'unknown')}")
            browser.close()
            return {"success": False, "error": str(e)}


def _ensure_apply_url(url: str) -> str:
    """Lever job listing URLs need /apply appended to reach the form."""
    url = url.split("?")[0].rstrip("/")
    if not url.endswith("/apply"):
        url = url + "/apply"
    return url


def _get_resume_path(variant: str) -> Path | None:
    path = RESUME_DIR / f"{variant}.pdf"
    if path.exists():
        return path
    pdfs = list(RESUME_DIR.glob("*.pdf"))
    return pdfs[0] if pdfs else None


def _upload_resume(page, resume_path: Path) -> None:
    """Upload resume file — Lever always uses a standard file input."""
    try:
        # Lever's file input is usually inside a .resume-upload or .application-upload div
        file_input = page.query_selector("input[type='file']")
        if file_input:
            file_input.set_input_files(str(resume_path))
            human_delay(1.5, 2.5)
            return

        # Fallback: click the upload button and handle file chooser
        upload_btn = page.query_selector(
            ".resume-upload-button, button:has-text('Upload'), label[for*='resume']"
        )
        if upload_btn:
            with page.expect_file_chooser() as fc:
                upload_btn.click()
            fc.value.set_files(str(resume_path))
            human_delay(1.5, 2.5)
    except Exception as e:
        print(f"  [lever] Resume upload warning: {e}")


def _handle_custom_questions(page, answers: dict) -> None:
    """
    Handle Lever's custom application questions.
    These appear below the standard fields as additional form sections.
    """
    human_delay(0.5, 1)

    # ── Dropdown (select) questions ───────────────────────────────────────
    selects = page.query_selector_all("select")
    for sel in selects:
        try:
            label = _get_field_label(page, sel).lower()
            options = sel.query_selector_all("option")
            option_texts = [o.inner_text().lower() for o in options]

            # Work authorization
            if any(kw in label for kw in ["authorized", "eligib", "work in the us", "legal"]):
                _select_best_option(sel, options, option_texts,
                                    prefer=["yes", "authorized", "i am"])

            # Sponsorship
            elif any(kw in label for kw in ["sponsor", "visa"]):
                _select_best_option(sel, options, option_texts,
                                    prefer=["no", "not require", "i will not"])

            # How did you hear about us
            elif any(kw in label for kw in ["hear about", "referred", "how did"]):
                _select_best_option(sel, options, option_texts,
                                    prefer=["linkedin", "job board", "online"])

            # Location / remote preference
            elif any(kw in label for kw in ["remote", "location prefer", "work model"]):
                _select_best_option(sel, options, option_texts,
                                    prefer=["remote", "hybrid", "flexible"])

            # Veteran / disability / gender (EEOC) — prefer not to answer
            elif any(kw in label for kw in ["veteran", "disability", "gender", "race", "ethnic"]):
                _select_best_option(sel, options, option_texts,
                                    prefer=["prefer not", "decline", "i don't wish"])

        except Exception:
            continue

    # ── Radio button questions ─────────────────────────────────────────────
    _handle_lever_radios(page)

    # ── Text/textarea custom questions ────────────────────────────────────
    _handle_lever_text_questions(page, answers)


def _select_best_option(sel, options, option_texts: list[str],
                         prefer: list[str]) -> None:
    for i, text in enumerate(option_texts):
        if any(p in text for p in prefer):
            try:
                options[i].evaluate("el => el.selected = true")
                sel.dispatch_event("change")
                human_delay(0.2, 0.4)
                return
            except Exception:
                pass


def _handle_lever_radios(page) -> None:
    """Handle radio button custom questions on Lever."""
    # Lever wraps radio groups in .application-question divs
    question_groups = page.query_selector_all(
        ".application-question, .custom-question, [class*='question']"
    )
    for group in question_groups:
        try:
            label_el = group.query_selector("label, p, .question-label, legend")
            if not label_el:
                continue
            label = label_el.inner_text().lower()
            radios = group.query_selector_all("input[type='radio']")
            if not radios:
                continue

            if any(kw in label for kw in ["authorized", "work in the us", "legally"]):
                _click_radio_value(radios, prefer=["yes", "true"])
            elif any(kw in label for kw in ["sponsor", "visa"]):
                _click_radio_value(radios, prefer=["no", "false"])
            elif any(kw in label for kw in ["relocat"]):
                _click_radio_value(radios, prefer=["no", "false"])
            elif any(kw in label for kw in ["remote", "work remotely"]):
                _click_radio_value(radios, prefer=["yes", "open", "prefer remote"])
        except Exception:
            continue


def _click_radio_value(radios, prefer: list[str]) -> None:
    for radio in radios:
        val = (radio.get_attribute("value") or "").lower()
        if any(p in val for p in prefer):
            try:
                radio.check()
                human_delay(0.2, 0.4)
                return
            except Exception:
                pass
    # If no match by value, click first option (usually "Yes")
    try:
        radios[0].check()
        human_delay(0.2, 0.4)
    except Exception:
        pass


def _handle_lever_text_questions(page, answers: dict) -> None:
    """Fill text custom questions on Lever using context matching."""
    # Find unfilled text inputs that aren't the standard fields
    standard_names = {"name", "email", "phone", "org",
                      "urls[LinkedIn]", "urls[GitHub]", "urls[Portfolio]"}
    inputs = page.query_selector_all("input[type='text'], input[type='number']")

    for inp in inputs:
        try:
            name = inp.get_attribute("name") or ""
            if name in standard_names:
                continue
            if not inp.is_visible():
                continue
            if inp.input_value().strip():
                continue

            placeholder = (inp.get_attribute("placeholder") or "").lower()
            label = _get_field_label(page, inp).lower()
            context = f"{name} {placeholder} {label}"

            if any(kw in context for kw in ["salary", "compensation", "expected"]):
                inp.fill("175000")
            elif any(kw in context for kw in ["year", "experience"]):
                inp.fill("4")
            elif any(kw in context for kw in ["start", "notice", "available"]):
                inp.fill("2 weeks")
            elif any(kw in context for kw in ["city", "location"]):
                inp.fill(answers["location"])

            human_delay(0.2, 0.4)
        except Exception:
            continue


def _get_field_label(page, element) -> str:
    """Try to find the label associated with a form element."""
    try:
        el_id = element.get_attribute("id")
        if el_id:
            label = page.query_selector(f"label[for='{el_id}']")
            if label:
                return label.inner_text()
        # Try parent container
        parent = element.evaluate_handle("el => el.closest('.application-question, .field, .form-group')")
        if parent:
            label = parent.query_selector("label, legend, p")
            if label:
                return label.inner_text()
    except Exception:
        pass
    return ""


def _submit(page, job: dict) -> dict:
    """Click submit and verify confirmation."""
    submit_btn = page.query_selector(
        "button[type='submit'], "
        "input[type='submit'], "
        "button:has-text('Submit application'), "
        "button:has-text('Submit'), "
        ".submit-app-btn"
    )

    if not submit_btn:
        screenshot_on_error(page, f"lever_no_submit_{job.get('id','')}")
        return {"success": False, "error": "Submit button not found"}

    submit_btn.click()
    human_delay(3, 5)

    page_text = page.inner_text("body").lower()
    success_signals = [
        "application submitted", "thank you for applying",
        "successfully submitted", "we received your application",
        "your application has been received", "thanks for applying",
        "you've applied",
    ]
    if any(s in page_text for s in success_signals):
        return {"success": True, "method": "lever"}

    error_el = page.query_selector(".error-message, .field-error, [class*='error']")
    if error_el:
        error_text = error_el.inner_text()[:200]
        screenshot_on_error(page, f"lever_error_{job.get('id','')}")
        return {"success": False, "error": f"Form error: {error_text}"}

    return {"success": True, "method": "lever"}
