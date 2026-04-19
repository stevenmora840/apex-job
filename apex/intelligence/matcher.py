"""
Job qualification scoring via Claude API.
Scores each job 0-100 against Steven's profile and returns structured rationale.
"""

import json
import os
from pathlib import Path
import anthropic
from apex.database import get_unscored_jobs, update_job_score, get_setting

PROFILE_PATH = Path(__file__).parent.parent.parent / "config" / "profile.json"

SYSTEM_PROMPT = """You are a precise job qualification analyst. You evaluate job descriptions
against a candidate's profile and return structured JSON scores. Be accurate and honest —
do not inflate scores. A score of 85+ means the candidate is exceptionally strong for this role.
Note: Clearance is no longer required - it's a bonus, not a filter."""

HARD_FILTERS = """
HARD FILTERS — if ANY of these match, return score=0 and action="skip" immediately, no further scoring needed:
1. JOB IS OUTSIDE THE USA: Location is in another country (Canada, UK, India, etc.) → SKIP
2. ROLE IS SOFTWARE ENGINEERING / CODING-HEAVY: Title or description primarily requires writing production code,
   software development, backend/frontend/full-stack engineering, DevOps, SRE, ML engineering, or software architecture.
   Note: Data Analyst roles that use SQL or light Python scripting are NOT coding roles — only skip if the role
   is fundamentally a software development position requiring strong programming skills.
3. FULLY ONSITE ROLE FAR OUTSIDE LA: If the role is fully onsite AND located in a different state (not California)
   or in a city 100+ miles away from LA (e.g., San Francisco, San Diego, Riverside). Hybrid roles, remote, or onsite
   within Southern California should NOT be skipped. Even if not perfect location, score it.
"""

SCORING_RUBRIC = """
Score the candidate on this job using these weighted criteria:

1. SKILLS_OVERLAP (40%): What % of required technical skills does the candidate have? Multiply by 40.
   Note: candidate's coding/programming skill is below average — penalize roles requiring strong software dev skills.
2. SALARY_RANGE (30%): If salary is posted and meets/exceeds candidate floor ($150k), 30pts. Unknown = 15pts. Below floor = 0pts.
3. LOCATION_MATCH (20%): Remote/LA/hybrid = 20pts. Requires relocation = 0pts.
4. CLEARANCE_BONUS (10%): If role requires clearance, candidate has Active Secret = 10pts. Otherwise = 0pts (no penalty).

Return ONLY valid JSON, no other text:
{
  "score": <integer 0-100>,
  "action": <"auto_apply"|"review"|"stretch"|"skip">,
  "rationale": "<2-3 sentence explanation>",
  "strengths": ["<strength 1>", "<strength 2>", "<strength 3>"],
  "gaps": ["<gap 1>", "<gap 2>"],
  "resume_variant": <"defense_analytics"|"tech_analytics"|"hybrid_me_data">,
  "cover_letter_tone": <"formal"|"direct"|"technical">,
  "salary_note": "<brief salary intel if available>"
}

Action thresholds: auto_apply=85+, review=70-84, stretch=55-69, skip=<55
"""


def load_profile() -> dict:
    with open(PROFILE_PATH) as f:
        return json.load(f)


def score_job(job: dict, profile: dict | None = None) -> dict:
    """Score a single job against the candidate profile. Returns scoring dict."""
    if profile is None:
        profile = load_profile()

    client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])

    prompt = f"""
CANDIDATE PROFILE:
Name: {profile['personal']['name']}
Clearance: {profile['clearance']['level']} - {profile['clearance']['status']}
Current Role: {profile['experience'][0]['title']} at {profile['experience'][0]['company']}
Years Experience: ~4 years data analytics + Mechanical Engineering degree
Primary Skills: {', '.join(profile['skills']['primary'])}
Secondary Skills: {', '.join(profile['skills']['secondary'])}
Education: {profile['education'][0]['degree']} - {profile['education'][0]['school']}
Target Salary: ${profile['target']['salary_floor']:,} minimum, ${profile['target']['salary_target']:,} target
Location: {', '.join(profile['target']['locations'])}
Coding Skill Level: {profile['target'].get('coding_skill_level', 'below_average')} (not a programmer)
Languages: {', '.join(profile['personal']['languages'])}

TOP ACHIEVEMENTS:
{chr(10).join('- ' + a for a in profile['experience'][0]['highlights'][:5])}

─────────────────────────────────────────────

JOB TO SCORE:
Title: {job.get('title', 'N/A')}
Company: {job.get('company', 'N/A')}
Location: {job.get('location', 'N/A')}
Salary: {job.get('salary_text') or ('$' + str(job.get('salary_min', '')) + ' - $' + str(job.get('salary_max', '')) if job.get('salary_min') else 'Not posted')}
Source: {job.get('source', 'N/A')}
Description:
{(job.get('description') or '')[:3000]}

─────────────────────────────────────────────

{HARD_FILTERS}

{SCORING_RUBRIC}
"""

    response = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=600,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": prompt}]
    )

    raw = response.content[0].text.strip()
    # Strip markdown code fences if present
    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]
    result = json.loads(raw.strip())
    return result


def run_matching_pass(batch_size: int = 30) -> dict:
    """Score all unscored jobs. Returns summary counts."""
    profile = load_profile()
    jobs = get_unscored_jobs(limit=batch_size)

    if not jobs:
        return {"processed": 0, "queued": 0, "skipped": 0}

    queued = skipped = errors = 0
    for job in jobs:
        try:
            result = score_job(job, profile)
            update_job_score(
                job_id=job["id"],
                score=result["score"],
                rationale=result["rationale"],
                strengths=result.get("strengths", []),
                gaps=result.get("gaps", []),
                action=result["action"]
            )
            if result["action"] == "skip":
                skipped += 1
            else:
                queued += 1
        except Exception as e:
            errors += 1
            print(f"  [matcher] Error scoring {job['company']} - {job['title']}: {e}")

    return {
        "processed": len(jobs),
        "queued": queued,
        "skipped": skipped,
        "errors": errors
    }
