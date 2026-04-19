"""
LinkedIn Easy Apply Automation
Automates job applications on LinkedIn using Playwright.
"""

import asyncio
import os
import sys
from pathlib import Path
from datetime import datetime
import sqlite3


async def apply_to_linkedin_jobs(jobs: list) -> dict:
    """
    Apply to multiple LinkedIn jobs using Easy Apply.

    Args:
        jobs: List of job dicts with 'id', 'url', 'company', 'title', 'cover_letter'

    Returns:
        dict: {applied: count, failed: count, errors: []}
    """
    from playwright.async_api import async_playwright

    email = os.environ.get('LINKEDIN_EMAIL')
    password = os.environ.get('LINKEDIN_PASSWORD')

    if not email or not password:
        return {
            "applied": 0,
            "failed": len(jobs),
            "errors": ["LinkedIn credentials not found in environment"]
        }

    results = {"applied": 0, "failed": 0, "errors": []}

    async with async_playwright() as p:
        # Launch browser with visible window for debugging
        browser = await p.chromium.launch(headless=False)
        context = await browser.new_context()
        page = await context.new_page()

        try:
            # Step 1: Login to LinkedIn
            print("\n[LinkedIn] Logging in...")
            await page.goto("https://www.linkedin.com/login", wait_until="domcontentloaded")
            await page.fill('input[name="session_key"]', email)
            await page.fill('input[name="session_password"]', password)
            await page.click('button[type="submit"]')

            # Wait for login to complete
            await page.wait_for_url("https://www.linkedin.com/feed/**", timeout=30000)
            print("[LinkedIn] Login successful")

            # Step 2: Apply to each job
            for i, job in enumerate(jobs, 1):
                job_id = job.get('id')
                url = job.get('url')
                company = job.get('company')
                title = job.get('title')
                cover_letter = job.get('cover_letter', '')

                print(f"\n[{i}/{len(jobs)}] Applying to {company} - {title}")

                try:
                    # Navigate to job posting
                    await page.goto(url, wait_until="domcontentloaded")
                    await page.wait_for_timeout(2000)  # Wait for page to fully load

                    # Click Easy Apply button - try multiple selectors
                    easy_apply_clicked = False
                    try:
                        # Wait a bit for the button to be visible
                        await page.wait_for_timeout(1500)

                        # Try different selectors for the Easy Apply button
                        selectors = [
                            'button[aria-label*="Easy Apply"]',
                            'a[aria-label*="Easy Apply"]',
                            'div[aria-label*="Easy Apply"]',
                            'button:text("Easy Apply")',
                            'a:text("Easy Apply")',
                        ]

                        for selector in selectors:
                            try:
                                btn = await page.query_selector(selector)
                                if btn and await btn.is_visible():
                                    await btn.click()
                                    easy_apply_clicked = True
                                    print(f"     [OK] Clicked Easy Apply")
                                    break
                            except:
                                pass

                        if not easy_apply_clicked:
                            # Try using page.click with text matching
                            try:
                                await page.click('button:has-text("Easy Apply")')
                                easy_apply_clicked = True
                                print(f"     [OK] Clicked Easy Apply")
                            except:
                                pass

                        if not easy_apply_clicked:
                            raise Exception("Easy Apply button not found")

                    except Exception as e:
                        print(f"     [FAIL] Could not click Easy Apply: {e}")
                        results["failed"] += 1
                        results["errors"].append(f"{company}: {str(e)}")
                        continue

                    # Wait for modal to appear
                    await page.wait_for_timeout(2000)

                    # Try to fill cover letter if there's a text field
                    try:
                        # Look for cover letter textarea
                        cl_field = await page.query_selector('textarea')
                        if cl_field:
                            await cl_field.fill(cover_letter[:500])
                            print(f"     [OK] Added cover letter")
                    except:
                        pass

                    # Click Submit/Review/Next button
                    try:
                        submit_selectors = [
                            'button[aria-label*="Submit"]',
                            'button:text("Submit")',
                            'button:text("Review")',
                            'button:text("Next")',
                            'button:text("Continue")',
                        ]

                        submit_found = False
                        for selector in submit_selectors:
                            try:
                                btn = await page.query_selector(selector)
                                if btn and await btn.is_visible():
                                    await btn.click()
                                    submit_found = True
                                    print(f"     [OK] Submitted application")
                                    break
                            except:
                                pass

                        if submit_found:
                            await page.wait_for_timeout(2000)
                            results["applied"] += 1
                            _mark_application_submitted(job_id)
                        else:
                            raise Exception("Submit button not found")

                    except Exception as e:
                        print(f"     [FAIL] Could not submit: {e}")
                        results["failed"] += 1
                        results["errors"].append(f"{company}: {str(e)}")

                except Exception as e:
                    print(f"     [FAIL] Error: {str(e)[:80]}")
                    results["failed"] += 1
                    results["errors"].append(f"{company}: {str(e)[:100]}")

        finally:
            await browser.close()

    return results


def _mark_application_submitted(job_id: str) -> None:
    """Mark a job as having its application submitted in the database."""
    try:
        conn = sqlite3.connect('data/apex_job.db')
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE applications
            SET status = 'submitted', method = 'linkedin_easy_apply'
            WHERE job_id = ?
        """, (job_id,))
        conn.commit()
        conn.close()
    except Exception as e:
        print(f"     [WARN] Could not update database: {e}")


async def run_linkedin_applications():
    """Main entry point for LinkedIn automation."""
    # Load environment
    from dotenv import load_dotenv
    load_dotenv()

    # Get jobs from database
    conn = sqlite3.connect('data/apex_job.db')
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    cursor.execute("""
        SELECT j.id, j.url, j.company, j.title, a.cover_letter
        FROM applications a
        INNER JOIN jobs j ON a.job_id = j.id
        WHERE j.match_score >= 57 AND j.url LIKE '%linkedin%'
        ORDER BY j.match_score DESC
    """)

    jobs = [dict(row) for row in cursor.fetchall()]
    conn.close()

    if not jobs:
        print("No LinkedIn jobs found to apply to")
        return

    print(f"\n{'='*120}")
    print(f"LINKEDIN EASY APPLY AUTOMATION")
    print(f"{'='*120}")
    print(f"Found {len(jobs)} LinkedIn jobs to apply to\n")

    # Run applications
    results = await apply_to_linkedin_jobs(jobs)

    # Print results
    print(f"\n{'='*120}")
    print(f"RESULTS:")
    print(f"{'='*120}")
    print(f"  Applied:  {results['applied']}/{len(jobs)}")
    print(f"  Failed:   {results['failed']}/{len(jobs)}")

    if results['errors']:
        print(f"\n  Errors:")
        for error in results['errors'][:5]:  # Show first 5 errors
            print(f"    - {error}")


if __name__ == "__main__":
    asyncio.run(run_linkedin_applications())
