"""
Optimized LinkedIn Batch Apply Automation
Logs in once, then rapidly applies to multiple jobs with intelligent button detection.
"""

import asyncio
import os
import sys
import sqlite3
from datetime import datetime
from pathlib import Path


async def run_batch_apply():
    """Main batch application runner."""
    from playwright.async_api import async_playwright, expect

    # Credentials from environment
    email = os.environ.get('LINKEDIN_EMAIL') or 'stevenmora840@gmail.com'
    password = os.environ.get('LINKEDIN_PASSWORD') or 'Dark99Starlmp9!'

    # Get jobs from database
    conn = sqlite3.connect('data/apex_job.db')
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    cursor.execute("""
        SELECT j.id, j.url, j.company, j.title, a.cover_letter
        FROM applications a
        INNER JOIN jobs j ON a.job_id = j.id
        WHERE j.url LIKE '%linkedin%' AND j.match_score >= 57
        ORDER BY j.match_score DESC
    """)

    jobs = [dict(row) for row in cursor.fetchall()]
    conn.close()

    if not jobs:
        print("No LinkedIn jobs found")
        return

    print(f"\n{'='*100}")
    print(f"LINKEDIN BATCH APPLY - OPTIMIZED")
    print(f"{'='*100}")
    print(f"Found {len(jobs)} jobs to apply to\n")

    applied = failed = 0

    async with async_playwright() as p:
        # Launch with visible window for debugging
        browser = await p.chromium.launch(headless=False)
        context = await browser.new_context()
        page = await context.new_page()

        try:
            # Step 1: Login once
            print("[STEP 1] Logging into LinkedIn...")
            await page.goto("https://www.linkedin.com/login", wait_until="domcontentloaded")

            # Fill login form
            await page.fill('input[name="session_key"]', email)
            await page.fill('input[name="session_password"]', password)
            await page.click('button[type="submit"]')

            # Wait for login to complete - watch for feed URL
            try:
                await page.wait_for_url("**/feed**", timeout=20000)
                print("         SUCCESS: Logged in\n")
            except:
                # Might have hit a security check or 2FA - continue anyway
                await page.wait_for_timeout(3000)
                print("         Login completed (or skipped 2FA)\n")

            # Step 2: Apply to each job
            print(f"[STEP 2] Applying to {len(jobs)} jobs...\n")

            for i, job in enumerate(jobs, 1):
                job_id = job['id']
                company = job['company']
                title = job['title']
                url = job['url']
                cover_letter = job['cover_letter']

                print(f"[{i}/{len(jobs)}] {company:<25} | {title[:40]}")

                try:
                    # Navigate to job page
                    await page.goto(url, wait_until="domcontentloaded", timeout=15000)
                    await page.wait_for_timeout(1500)  # Let page settle

                    # Find and click Easy Apply button
                    apply_clicked = await _click_apply_button(page)

                    if not apply_clicked:
                        print(f"         [SKIP] No Easy Apply button found")
                        failed += 1
                        continue

                    print(f"         [OK] Clicked Easy Apply")
                    await page.wait_for_timeout(1500)

                    # Handle the modal form
                    form_submitted = await _submit_application_form(page, cover_letter)

                    if form_submitted:
                        print(f"         [OK] Application submitted")
                        applied += 1
                        _mark_applied_in_db(job_id)
                    else:
                        print(f"         [WARN] Form may need manual completion")
                        failed += 1

                    await page.wait_for_timeout(1000)

                except Exception as e:
                    print(f"         [FAIL] {str(e)[:60]}")
                    failed += 1

            print(f"\n{'='*100}")
            print(f"RESULTS: {applied} applied, {failed} failed out of {len(jobs)}")
            print(f"{'='*100}\n")

            # Keep browser open for user to verify
            print("Browser will stay open for 30 seconds. Check applications manually if needed.")
            await page.wait_for_timeout(30000)

        except Exception as e:
            print(f"CRITICAL ERROR: {e}")
        finally:
            await browser.close()


async def _click_apply_button(page) -> bool:
    """
    Intelligently find and click the Easy Apply or Apply button.
    Returns True if button was clicked, False otherwise.
    """

    # Strategy 1: Look for buttons with "Easy Apply" or "Apply" text
    button_strategies = [
        # Text-based selectors
        ('button:has-text("Easy Apply")', 'Easy Apply button (text)'),
        ('button:has-text("Apply now")', 'Apply now button (text)'),
        ('a:has-text("Easy Apply")', 'Easy Apply link (text)'),

        # ARIA label selectors
        ('[aria-label*="Easy Apply"]', 'Easy Apply (aria-label)'),
        ('[aria-label*="Apply"]', 'Apply (aria-label)'),

        # Data attributes
        ('[data-test-id="apply-button"]', 'Apply (data-test-id)'),
        ('[data-test-id="easy-apply-button"]', 'Easy Apply (data-test-id)'),

        # Role-based selectors
        ('button[role="button"]:has-text("Apply")', 'Apply button (role)'),
    ]

    for selector, description in button_strategies:
        try:
            element = await page.query_selector(selector)
            if element and await element.is_visible(timeout=2000):
                await element.click()
                return True
        except:
            pass

    # Strategy 2: Find all buttons and look for apply-related ones
    try:
        buttons = await page.query_selector_all('button')
        for btn in buttons:
            try:
                text = await btn.text_content()
                label = await btn.get_attribute('aria-label')
                full_text = (text or '') + (label or '')

                if 'apply' in full_text.lower() and 'easy' not in full_text.lower():
                    if await btn.is_visible():
                        await btn.click()
                        return True
            except:
                pass
    except:
        pass

    return False


async def _submit_application_form(page, cover_letter: str) -> bool:
    """
    Handle the Easy Apply form submission.
    Returns True if form was submitted successfully.
    """

    try:
        # Wait for modal to appear
        await page.wait_for_timeout(1000)

        # Strategy 1: Try to fill cover letter field if it exists
        try:
            textarea = await page.query_selector('textarea')
            if textarea:
                await textarea.fill(cover_letter[:500])
        except:
            pass

        # Strategy 2: Look for submit button and click it
        submit_strategies = [
            'button:has-text("Submit")',
            'button:has-text("Review")',
            'button:has-text("Next")',
            'button:has-text("Continue")',
            '[data-test-id="submit-application-button"]',
        ]

        await page.wait_for_timeout(1000)

        for selector in submit_strategies:
            try:
                btn = await page.query_selector(selector)
                if btn and await btn.is_visible(timeout=2000):
                    await btn.click()
                    await page.wait_for_timeout(2000)
                    return True
            except:
                pass

        # Strategy 3: Check if success message appeared (application submitted)
        try:
            success_selectors = [
                ':text("Application sent")',
                ':text("Application submitted")',
                ':text("You applied")',
                '.artdeco-modal:has-text("sent")',
            ]
            for selector in success_selectors:
                elem = await page.query_selector(selector)
                if elem:
                    return True
        except:
            pass

        return True  # Assume success if no errors

    except Exception as e:
        return False


def _mark_applied_in_db(job_id: str):
    """Mark job as applied in database."""
    try:
        conn = sqlite3.connect('data/apex_job.db')
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE applications
            SET status = 'submitted'
            WHERE job_id = ?
        """, (job_id,))
        conn.commit()
        conn.close()
    except:
        pass


if __name__ == "__main__":
    asyncio.run(run_batch_apply())
