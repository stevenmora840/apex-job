# APEX Job — Setup Guide

## 1. Install Dependencies

```bash
cd apex-job
pip install -r requirements.txt
playwright install chromium
```

## 2. Configure Environment

```bash
cp .env.example .env
```

Open `.env` and fill in:

| Variable | Required | Notes |
|---|---|---|
| `ANTHROPIC_API_KEY` | **YES** | Get from console.anthropic.com |
| `LINKEDIN_EMAIL` | Yes (for LinkedIn scraper + Easy Apply) | Your LinkedIn login |
| `LINKEDIN_PASSWORD` | Yes | Your LinkedIn password |
| `CLEARANCEJOBS_EMAIL` | Yes (for ClearanceJobs) | Your ClearanceJobs login |
| `CLEARANCEJOBS_PASSWORD` | Yes | |
| `TWILIO_*` | Optional | For SMS alerts when companies respond |
| `NEWS_API_KEY` | Optional | newsapi.org free tier — company news intel |

## 3. Generate Your Resume PDFs

```bash
python -m apex.profile.resume_gen
```

This creates 3 resume HTML files in `data/resumes/`:
- `defense_analytics.html` — for defense contractor roles
- `tech_analytics.html` — for tech company roles
- `hybrid_me_data.html` — for cross-disciplinary roles

**To convert to PDF:** Open each HTML file in Chrome → File → Print → Save as PDF

## 4. Set Up Gmail (Optional — for follow-up emails + daily digest)

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a project → Enable Gmail API + Google Calendar API
3. Create OAuth 2.0 credentials (Desktop App type)
4. Download JSON → save as `config/gmail_credentials.json`
5. First run will open a browser window to authorize

## 5. Initialize the Database

```bash
python main.py init
```

## 6. Launch the Dashboard

```bash
python main.py dashboard
```

Open **http://localhost:8000** in your browser.

## 7. Run Your First Discovery

In the dashboard, click **"▶ Run Discovery"** — or from CLI:

```bash
# Run all sources
python main.py discover

# Run specific sources only
python main.py discover --sources indeed,usajobs

# Score the discovered jobs
python main.py match
```

## 8. Start the Background Scheduler (optional)

Runs discovery + matching every 6 hours automatically:

```bash
python main.py schedule
```

---

## CLI Commands

```
python main.py dashboard     # Launch web dashboard (http://localhost:8000)
python main.py schedule      # Start background scheduler
python main.py discover      # Run discovery once
python main.py match         # Score unmatched jobs
python main.py apply         # Run auto-apply (if auto_mode=True)
python main.py followups     # Send due follow-up emails
python main.py status        # Show pipeline summary in terminal
python main.py init          # Initialize/reset database
```

---

## Dashboard Features

| Tab | What it does |
|---|---|
| **Review Queue** | See scored jobs — Approve (with editable cover letter) or Skip |
| **Pipeline** | All applications by status — update status as you get responses |
| **Performance Tracker** | Response rate by source/role, funnel chart, skill gap report |
| **Settings** | Adjust thresholds, toggle sources, set max daily applications |

**Auto Toggle (top right):**
- `SEMI-AUTO` — every application goes to your review queue (recommended to start)
- `FULL AUTO` — jobs scoring 88+ submit automatically while you sleep

---

## Budget Breakdown (~$15-18/month)

| Service | Cost | Purpose |
|---|---|---|
| Claude API | ~$10-14/mo | Job matching + cover letters |
| Twilio SMS | ~$1-2/mo | Response alerts (optional) |
| Google APIs | Free | Gmail + Calendar |
| NewsAPI | Free tier | Company news |
| **Total** | **~$13-18/mo** | Within $20 budget |

---

## File Structure

```
apex-job/
├── main.py                    # CLI entry point
├── scheduler.py               # Background scheduler daemon
├── config/
│   ├── profile.json           # Your profile (pre-populated from resume)
│   ├── settings.json          # System settings
│   └── watchlist.json         # Priority companies (Anduril, Palantir, SpaceX, etc.)
├── data/
│   ├── apex_job.db            # SQLite database (auto-created)
│   └── resumes/               # Generated resume variants
├── apex/
│   ├── database.py            # SQLite schema + all CRUD
│   ├── profile/
│   │   └── resume_gen.py      # 3-variant resume generator
│   ├── intelligence/
│   │   ├── matcher.py         # Claude API job scoring
│   │   ├── cover_letter.py    # Cover letter + follow-up generation
│   │   └── company_intel.py   # Company health scoring
│   ├── discovery/
│   │   ├── indeed.py          # Indeed RSS (no auth)
│   │   ├── usajobs.py         # USAJOBS federal API (no auth)
│   │   ├── clearance_jobs.py  # ClearanceJobs (needs login)
│   │   ├── linkedin.py        # LinkedIn (needs login)
│   │   ├── wellfound.py       # Wellfound startups
│   │   ├── hacker_news.py     # HN Who's Hiring monthly thread
│   │   └── watchlist_scraper.py  # Direct career pages (Anduril, etc.)
│   ├── automation/
│   │   ├── browser.py         # Playwright helpers
│   │   └── linkedin_apply.py  # LinkedIn Easy Apply bot
│   ├── pipeline/
│   │   ├── tracker.py         # Status transitions + follow-ups
│   │   └── offer_comparison.py # TC calculator + negotiation scripts
│   ├── notifications/
│   │   ├── gmail_client.py    # Gmail API + SMS
│   │   └── calendar_client.py # Google Calendar
│   └── dashboard/
│       ├── server.py          # FastAPI backend
│       └── static/
│           └── index.html     # Full dashboard UI
```
