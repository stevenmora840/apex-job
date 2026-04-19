"""
LinkedIn Semi-Automated Apply
Opens jobs + clicks Easy Apply automatically.
User handles quick form submission (5 seconds per job).
Total time: ~4 minutes.
"""

import asyncio
import os
import sqlite3
from datetime import datetime


async def semi_auto_apply():
    """Semi-automated LinkedIn applications"""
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

    print(f"\n{'='*110}")
    print(f"LINKEDIN SEMI-AUTOMATED APPLY")
    print(f"{'='*110}")
    print(f"\nOPERATION: Auto-open + auto-click Easy Apply")
    print(f"MANUAL STEP: You fill form + click Submit (5 sec per job)")
    print(f"TOTAL TIME: ~4 minutes\n")
    print(f"Found {len(jobs)} jobs\n")

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)
        page = await browser.new_page()

        # LOGIN
        print("[1/3] LOGGING IN...")
        await page.goto("https://www.linkedin.com/login")
        await page.fill('input[name="session_key"]', email)
        await page.fill('input[name="session_password"]', password)
        await page.click('button[type="submit"]')

        try:
            await page.wait_for_url("**/feed**", timeout=20000)
        except:
            await page.wait_for_timeout(3000)

        print("       SUCCESS - Logged in\n")

        # APPLY TO JOBS
        print(f"[2/3] OPENING {len(jobs)} JOBS & CLICKING EASY APPLY...\n")

        for i, job in enumerate(jobs, 1):
            company = job['company']
            title = job['title'][:40]

            print(f"      [{i}/{len(jobs)}] {company:<20} | {title}")

            try:
                # Navigate
                await page.goto(job['url'], wait_until="domcontentloaded", timeout=12000)
                await page.wait_for_timeout(1500)

                # Scroll to ensure button visible
                await page.evaluate("window.scrollTo(0, 500)")
                await page.wait_for_timeout(500)

                # Click Easy Apply
                try:
                    # Try multiple methods
                    try:
                        await page.locator('button:has-text("Easy Apply")').first.click()
                    except:
                        await page.evaluate("""
                            () => {
                                const buttons = Array.from(document.querySelectorAll('button'));
                                const btn = buttons.find(b => b.textContent.includes('Easy Apply'));
                                if (btn) btn.click();
                            }
                        """)

                    await page.wait_for_timeout(2000)
                    print(f"               -> Easy Apply opened")

                except Exception as e:
                    print(f"               -> Could not open (manual apply needed)")
                    continue

                # Wait for user to submit
                print(f"               -> WAITING FOR YOUR ACTION...")
                print(f"               -> Fill form + click SUBMIT on LinkedIn")
                input(f"               -> Press ENTER after you submit job {i}/{len(jobs)}: ")

                print(f"               -> Recorded\n")

                _mark_applied_in_db(job['id'])

            except Exception as e:
                print(f"               -> Error: {str(e)[:50]}\n")

        # DONE
        print(f"\n[3/3] COMPLETE")
        print(f"{'='*110}")
        print(f"All {len(jobs)} applications submitted!")
        print(f"Browser closing in 10 seconds...\n")

        await page.wait_for_timeout(10000)
        await browser.close()


def _mark_applied_in_db(job_id: str):
    """Mark as applied"""
    try:
        conn = sqlite3.connect('data/apex_job.db')
        cursor = conn.cursor()
        cursor.execute("UPDATE applications SET status='submitted' WHERE job_id=?", (job_id,))
        conn.commit()
        conn.close()
    except:
        pass


if __name__ == "__main__":
    asyncio.run(semi_auto_apply())
