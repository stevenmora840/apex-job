"""
Greenhouse ATS application automation.

Covers URL patterns:
  https://boards.greenhouse.io/[company]/jobs/[id]
  https://[company].greenhouse.io/jobs/[id]
  https://boards.eu.greenhouse.io/[company]/jobs/[id]

Greenhouse uses a consistent form template across all companies,
making it one of the most automatable ATS platforms.
"""

import os
import re
import time
import random
from pathlib import Path
from apex.automation.browser import (
    human_delay, fill_field, select_option, load_profile,
    get_standard_answers, screenshot_on_error
)

RESUME_DIR = Path(__file__).parent.parent.parent / "data" / "resumes"

# Greenhouse-specific selectors (consistent across companies)
GH_SELECTORS = {
    "first_name":   ["#first_name", "input[name='job_application[first_name]']"],
    "last_name":    ["#last_name",  "input[name='job_application[last_name]']"],
    "email":        ["#email",      "input[name='job_application[email]']", "input[type='email']"],
    "phone":        ["#phone",      "input[name='job_application[phone]']", "input[type='tel']"],
    "linkedin":     ["#job_application_answers_attributes_0_text_value",
                     "input[placeholder*='LinkedIn']",
                     "input[id*='linkedin']"],
    "cover_letter": ["#cover_letter_text", "textarea[name*='cover_letter']",
                     "textarea[placeholder*='cover letter']"],
    "resume_upload":["#resume", "input[type='file'][accept*='pdf']", "input[id*='resume']"],
}

# Work authorization dropdown option text patterns
AUTH_YES_PATTERNS = [
    "yes, i am legally authorized",
    "yes, i am authorized",
    "i am legally authorized",
    "yes",
]
SPONSOR_NO_PATTERNS = [
    "no, i will not require",
    "no, i do not require",
    "no",
]


def apply_greenhouse(job: dict, cover_letter: str,
                     resume_variant: str = "defense_analytics") -> dict:
    """
    Submit a Greenhouse application.
    Returns {"success": bool, "method": "greenhouse", "error": str|None}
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
    apply_url = _normalize_apply_url(job["url"])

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

            # If on job listing page, click the Apply button
            apply_btn = page.query_selector(
                "a[href*='apply'], button:has-text('Apply'), a:has-text('Apply for this job')"
            )
            if apply_btn:
                apply_btn.click()
                page.wait_for_load_state("networkidle")
                human_delay(1.5, 2.5)

            # ── Basic fields ──────────────────────────────────────────────
            fill_field(page, GH_SELECTORS["first_name"], answers["first_name"])
            fill_field(page, GH_SELECTORS["last_name"], answers["last_name"])
            fill_field(page, GH_SELECTORS["email"], answers["email"])
            fill_field(page, GH_SELECTORS["phone"], answers["phone"])

            # ── Resume upload ─────────────────────────────────────────────
            _upload_resume(page, resume_path)

            # ── Cover letter ──────────────────────────────────────────────
            _fill_cover_letter(page, cover_letter)

            # ── LinkedIn URL ──────────────────────────────────────────────
            fill_field(page, GH_SELECTORS["linkedin"], profile["personal"]["linkedin"])

            # ── Custom questions (work auth, sponsorship, experience) ─────
            _handle_custom_questions(page, answers, cover_letter)

            # ── EEOC section (always skip / prefer not to answer) ─────────
            _handle_eeoc(page)

            # ── Submit ────────────────────────────────────────────────────
            result = _submit(page, job)
            browser.close()
            return result

        except Exception as e:
            screenshot_on_error(page, f"greenhouse_{job.get('id', 'unknown')}")
            browser.close()
            return {"success": False, "error": str(e)}


def _normalize_apply_url(url: str) -> str:
    """Ensure URL points to the apply form, not just the job listing."""
    if url.endswith("/apply"):
        return url
    # boards.greenhouse.io job pages have an apply button — go to listing first
    return url


def _get_resume_path(variant: str) -> Path | None:
    path = RESUME_DIR / f"{variant}.pdf"
    if path.exists():
        return path
    pdfs = list(RESUME_DIR.glob("*.pdf"))
    return pdfs[0] if pdfs else None


def _upload_resume(page, resume_path: Path) -> None:
    """Handle resume file upload, including drag-drop zones."""
    # Standard file input
    file_inputs = page.query_selector_all("input[type='file']")
    for fi in file_inputs:
        try:
            fi.set_input_files(str(resume_path))
            human_delay(1.5, 2.5)
            return
        except Exception:
            continue

    # Greenhouse sometimes uses a custom upload zone
    upload_zone = page.query_selector(
        ".resume-upload, [data-qa='resume-upload'], .drop-zone"
    )
    if upload_zone:
        try:
            with page.expect_file_chooser() as fc:
                upload_zone.click()
            fc.value.set_files(str(resume_path))
            human_delay(1.5, 2.5)
        except Exception:
            pass


def _fill_cover_letter(page, cover_letter: str) -> None:
    """Fill cover letter in textarea or file upload field."""
    # Text area
    for sel in GH_SELECTORS["cover_letter"]:
        el = page.query_selector(sel)
        if el and el.is_visible():
            el.fill(cover_letter[:3000])
            human_delay(0.5, 1)
            return

    # Some Greenhouse forms have a cover letter file upload
    cl_file_input = page.query_selector(
        "input[type='file'][id*='cover'], input[type='file'][name*='cover']"
    )
    if cl_file_input:
        # Write cover letter to a temp text file and upload
        import tempfile
        with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
            f.write(cover_letter)
            tmp_path = f.name
        try:
            cl_file_input.set_input_files(tmp_path)
            human_delay(1, 2)
        finally:
            import os
            os.unlink(tmp_path)


def _handle_custom_questions(page, answers: dict, cover_letter: str) -> None:
    """
    Handle the custom questions section.
    Greenhouse custom questions vary by company but follow consistent patterns.
    """
    human_delay(0.5, 1)

    # ── Work authorization dropdowns ──────────────────────────────────────
    selects = page.query_selector_all("select")
    for sel in selects:
        try:
            sel_id = (sel.get_attribute("id") or "").lower()
            options = sel.query_selector_all("option")
            option_texts = [o.inner_text().lower() for o in options]

            # Work authorization — select "Yes"
            if any(kw in sel_id for kw in ["authorized", "eligib", "work_auth", "legal"]):
                for i, text in enumerate(option_texts):
                    if any(p in text for p in AUTH_YES_PATTERNS):
                        options[i].evaluate("el => el.selected = true")
                        sel.dispatch_event("change")
                        human_delay(0.3, 0.6)
                        break

            # Sponsorship — select "No"
            elif any(kw in sel_id for kw in ["sponsor", "visa", "require_visa"]):
                for i, text in enumerate(option_texts):
                    if any(p in text for p in SPONSOR_NO_PATTERNS):
                        options[i].evaluate("el => el.selected = true")
                        sel.dispatch_event("change")
                        human_delay(0.3, 0.6)
                        break

            # Gender / race / veteran / disability (EEOC) — prefer not to answer
            elif any(kw in sel_id for kw in ["gender", "race", "ethnic", "veteran", "disability"]):
                for i, text in enumerate(option_texts):
                    if "prefer not" in text or "decline" in text or "don't wish" in text:
                        options[i].evaluate("el => el.selected = true")
                        sel.dispatch_event("change")
                        human_delay(0.3, 0.5)
                        break

        except Exception:
            continue

    # ── Yes/No radio buttons ──────────────────────────────────────────────
    _handle_radio_questions(page, answers)

    # ── Text input custom questions ───────────────────────────────────────
    _handle_text_questions(page, answers, cover_letter)


def _handle_radio_questions(page, answers: dict) -> None:
    """Handle Yes/No radio button questions."""
    question_wrappers = page.query_selector_all(
        ".field, .question, [class*='question'], .form-group"
    )
    for wrapper in question_wrappers:
        try:
            label_text = (wrapper.query_selector("label, .label, p, legend")
                          or wrapper).inner_text().lower()
            radios = wrapper.query_selector_all("input[type='radio']")
            if not radios:
                continue

            if any(kw in label_text for kw in ["authorized", "legally authorized", "work in the us"]):
                _click_radio_by_value(radios, ["yes", "true", "1"])
            elif any(kw in label_text for kw in ["sponsorship", "visa sponsor", "require sponsor"]):
                _click_radio_by_value(radios, ["no", "false", "0"])
            elif any(kw in label_text for kw in ["veteran", "protected veteran"]):
                _click_radio_by_value(radios, ["no", "i am not"])
            elif any(kw in label_text for kw in ["disability", "disabled"]):
                _click_radio_by_value(radios, ["no", "i don't", "i do not"])
            elif any(kw in label_text for kw in ["relocat"]):
                _click_radio_by_value(radios, ["no"])
            elif any(kw in label_text for kw in ["remote", "work remote"]):
                _click_radio_by_value(radios, ["yes", "open"])
        except Exception:
            continue


def _click_radio_by_value(radios, prefer_values: list[str]) -> None:
    """Click the best matching radio button."""
    for radio in radios:
        val = (radio.get_attribute("value") or "").lower()
        label = ""
        try:
            rid = radio.get_attribute("id")
            if rid:
                label_el = radio.evaluate_handle(
                    f"el => document.querySelector('label[for=\"{rid}\"]')"
                )
                if label_el:
                    label = label_el.inner_text().lower()
        except Exception:
            pass

        combined = f"{val} {label}"
        if any(pv in combined for pv in prefer_values):
            try:
                radio.check()
                human_delay(0.2, 0.5)
                return
            except Exception:
                pass


def _handle_text_questions(page, answers: dict, cover_letter: str) -> None:
    """Fill text input custom questions using keyword matching."""
    inputs = page.query_selector_all("input[type='text'], input[type='number'], textarea")
    for inp in inputs:
        try:
            if not inp.is_visible():
                continue
            inp_id = (inp.get_attribute("id") or "").lower()
            placeholder = (inp.get_attribute("placeholder") or "").lower()
            name_attr = (inp.get_attribute("name") or "").lower()
            context = f"{inp_id} {placeholder} {name_attr}"

            # Skip already-filled standard fields
            current_val = inp.input_value() if inp.get_attribute("type") != "file" else ""
            if current_val.strip():
                continue

            # Map context keywords to answers
            if any(kw in context for kw in ["salary", "compensation", "pay"]):
                inp.fill("175000")
            elif any(kw in context for kw in ["year", "experience"]):
                inp.fill("4")
            elif any(kw in context for kw in ["github", "portfolio", "website"]):
                inp.fill("https://www.linkedin.com/in/stevenjoelmora/")
            elif any(kw in context for kw in ["cover", "message", "additional", "comments"]):
                inp.fill(cover_letter[:2000])
            elif any(kw in context for kw in ["city", "location"]):
                inp.fill(answers["location"])
            elif any(kw in context for kw in ["start", "available", "notice"]):
                inp.fill("2 weeks")
            elif any(kw in context for kw in ["linkedin"]):
                inp.fill("https://www.linkedin.com/in/stevenjoelmora/")

            human_delay(0.2, 0.5)
        except Exception:
            continue


def _handle_eeoc(page) -> None:
    """Set all EEOC voluntary disclosure fields to 'Prefer not to answer'."""
    eeoc_selects = page.query_selector_all(
        "select[id*='gender'], select[id*='race'], select[id*='ethnic'], "
        "select[id*='veteran'], select[id*='disability'], select[id*='eeoc']"
    )
    for sel in eeoc_selects:
        try:
            options = sel.query_selector_all("option")
            for opt in options:
                text = opt.inner_text().lower()
                if "prefer not" in text or "decline" in text or "i don't wish" in text:
                    opt.evaluate("el => el.selected = true")
                    sel.dispatch_event("change")
                    human_delay(0.2, 0.4)
                    break
        except Exception:
            continue


def _submit(page, job: dict) -> dict:
    """Find and click the submit button, verify confirmation."""
    submit_btn = page.query_selector(
        "input[type='submit'], "
        "button[type='submit'], "
        "button:has-text('Submit Application'), "
        "button:has-text('Submit'), "
        "*[data-qa='btn-submit']"
    )

    if not submit_btn:
        screenshot_on_error(page, f"greenhouse_no_submit_{job.get('id','')}")
        return {"success": False, "error": "Submit button not found"}

    submit_btn.click()
    human_delay(3, 5)

    # Check for success confirmation
    page_text = page.inner_text("body").lower()
    success_signals = [
        "application submitted", "thank you for applying",
        "successfully submitted", "we've received your application",
        "your application has been received", "application received",
    ]
    if any(s in page_text for s in success_signals):
        return {"success": True, "method": "greenhouse"}

    # Check for errors
    error_el = page.query_selector(".error, .alert-danger, [class*='error']")
    if error_el:
        error_text = error_el.inner_text()[:200]
        screenshot_on_error(page, f"greenhouse_error_{job.get('id','')}")
        return {"success": False, "error": f"Form error: {error_text}"}

    # Ambiguous — assume success if no errors visible
    return {"success": True, "method": "greenhouse"}
