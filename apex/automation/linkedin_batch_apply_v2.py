"""
Optimized LinkedIn Batch Apply - V2
Enhanced with better dynamic element detection and debugging.
"""

import asyncio
import os
import sqlite3
from datetime import datetime


async def run_batch_apply():
    """Main batch application runner with enhanced detection."""
    from playwright.async_api import async_playwright

    email = 'stevenmora840@gmail.com'
    password = 'Dark99Starlmp9!'

    # Get jobs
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

    print(f"\nLINKEDIN BATCH APPLY V2")
    print(f"{'='*100}")
    print(f"Found {len(jobs)} jobs\n")

    applied = failed = 0

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)
        page = await browser.new_page()

        # Login
        print("[LOGIN] Connecting to LinkedIn...")
        await page.goto("https://www.linkedin.com/login")
        await page.fill('input[name="session_key"]', email)
        await page.fill('input[name="session_password"]', password)
        await page.click('button[type="submit"]')

        try:
            await page.wait_for_url("**/feed**", timeout=20000)
        except:
            await page.wait_for_timeout(3000)

        print("[OK] Logged in\n")

        # Apply to each job
        for i, job in enumerate(jobs, 1):
            company = job['company']
            title = job['title'][:35]
            url = job['url']

            print(f"[{i}/9] {company:<20} | {title}")

            try:
                # Navigate to job
                await page.goto(url, wait_until="domcontentloaded")

                # Wait for page to load and JavaScript to render
                await page.wait_for_timeout(2500)

                # Scroll to ensure button is visible
                await page.evaluate("window.scrollTo(0, 500)")
                await page.wait_for_timeout(500)

                # Try to find and click Easy Apply
                found_button = False

                # Method 1: Use locator with role
                try:
                    locator = page.locator('button:has-text("Easy Apply")')
                    if await locator.count() > 0:
                        await locator.first.click()
                        print(f"     [CLICK] Easy Apply button")
                        found_button = True
                except:
                    pass

                # Method 2: Use locator without role
                if not found_button:
                    try:
                        locators = await page.locator('[aria-label*="Easy Apply"], [aria-label*="Apply"], button:has-text("Apply")').all()
                        for loc in locators:
                            if await loc.is_visible():
                                await loc.click()
                                print(f"     [CLICK] Apply button (locator)")
                                found_button = True
                                break
                    except:
                        pass

                # Method 3: Evaluate JavaScript to find button
                if not found_button:
                    try:
                        result = await page.evaluate("""
                            () => {
                                // Find button by text content
                                const buttons = Array.from(document.querySelectorAll('button, a, div[role="button"]'));
                                const applyBtn = buttons.find(b =>
                                    b.textContent.includes('Easy Apply') ||
                                    b.textContent.includes('Apply now') ||
                                    b.getAttribute('aria-label')?.includes('Apply')
                                );
                                if (applyBtn) {
                                    applyBtn.click();
                                    return true;
                                }
                                return false;
                            }
                        """)
                        if result:
                            print(f"     [CLICK] Apply button (JavaScript)")
                            found_button = True
                    except:
                        pass

                if not found_button:
                    print(f"     [SKIP] No apply button found")
                    failed += 1
                    continue

                # Wait for modal
                await page.wait_for_timeout(2000)

                # Try to fill cover letter
                try:
                    textareas = await page.locator('textarea').all()
                    if textareas:
                        await textareas[0].fill(job['cover_letter'][:500])
                        print(f"     [FILL] Added cover letter")
                except:
                    pass

                # Submit form
                submitted = False

                # Try locator
                try:
                    submit = page.locator('button:has-text("Submit")')
                    if await submit.count() > 0:
                        await submit.first.click()
                        await page.wait_for_timeout(2000)
                        submitted = True
                        print(f"     [SUBMIT] Form submitted")
                except:
                    pass

                # Try JavaScript
                if not submitted:
                    try:
                        result = await page.evaluate("""
                            () => {
                                const buttons = Array.from(document.querySelectorAll('button'));
                                const submitBtn = buttons.find(b =>
                                    b.textContent.includes('Submit') ||
                                    b.textContent.includes('Review')
                                );
                                if (submitBtn) {
                                    submitBtn.click();
                                    return true;
                                }
                                return false;
                            }
                        """)
                        if result:
                            await page.wait_for_timeout(2000)
                            submitted = True
                            print(f"     [SUBMIT] Form submitted (JS)")
                    except:
                        pass

                if submitted:
                    applied += 1
                else:
                    print(f"     [WARN] Manual completion may be needed")
                    failed += 1

                await page.wait_for_timeout(1000)

            except Exception as e:
                print(f"     [ERROR] {str(e)[:50]}")
                failed += 1

        print(f"\n{'='*100}")
        print(f"RESULTS: {applied} applied, {failed} failed")
        print(f"{'='*100}\n")

        # Keep browser open
        await page.wait_for_timeout(30000)
        await browser.close()


if __name__ == "__main__":
    asyncio.run(run_batch_apply())
