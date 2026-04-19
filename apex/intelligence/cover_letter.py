"""
Cover letter generation via Claude API.
Generates tailored 3-paragraph cover letters using Steven's achievements.
"""

import json
import os
from pathlib import Path
import anthropic

PROFILE_PATH = Path(__file__).parent.parent.parent / "config" / "profile.json"

SYSTEM_PROMPT = """You are an expert technical recruiter and career coach who writes
exceptional cover letters. You write concisely, specifically, and compellingly.
You never use filler phrases like "I am excited to apply" or "I believe I would be
a great fit." Every sentence earns its place."""

DEFENSE_TONE = """
Tone: Professional, mission-driven, precise. Speak to impact and reliability.
Vocabulary: Use terms like "operational efficiency," "mission capability," "readiness,"
"cross-functional stakeholders," "data-driven decision-making."
"""

TECH_TONE = """
Tone: Direct, results-first, no jargon. Lead with numbers and outcomes.
Vocabulary: Use terms like "automated," "scaled," "shipped," "reduced friction,"
"data pipeline," "analytics infrastructure."
"""

TECHNICAL_TONE = """
Tone: Technical depth with leadership context. Bridge engineering rigor and data analytics.
Vocabulary: Use terms like "systems architecture," "FEA," "data modeling," "SQL pipelines,"
"cross-disciplinary," "engineering foundation."
"""


def load_profile() -> dict:
    with open(PROFILE_PATH) as f:
        return json.load(f)


def generate_cover_letter(job: dict, company_intel: dict | None = None,
                          tone: str = "formal", variant: str = "defense_analytics") -> str:
    """
    Generate a tailored cover letter for a job.

    Args:
        job: Job dict from database
        company_intel: Optional company context (funding, news, mission)
        tone: 'formal' | 'direct' | 'technical'
        variant: resume variant used for this application
    """
    profile = load_profile()
    client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])

    tone_instructions = {
        "formal": DEFENSE_TONE,
        "direct": TECH_TONE,
        "technical": TECHNICAL_TONE
    }.get(tone, DEFENSE_TONE)

    company_context = ""
    if company_intel:
        parts = []
        if company_intel.get("funding_stage"):
            parts.append(f"Funding stage: {company_intel['funding_stage']}")
        if company_intel.get("notes"):
            parts.append(f"Context: {company_intel['notes']}")
        if company_intel.get("news_summary"):
            parts.append(f"Recent news: {company_intel['news_summary']}")
        if parts:
            company_context = "COMPANY INTELLIGENCE:\n" + "\n".join(parts)

    prompt = f"""
Write a cover letter for this job application. Use the 3-paragraph formula:

P1 — WHY THIS COMPANY SPECIFICALLY (not generic enthusiasm)
Reference something specific about the company: their mission, a recent initiative, their tech,
their growth stage, or why this role matters to their business. 1-3 sentences.

P2 — YOUR SINGLE STRONGEST RELEVANT ACHIEVEMENT mapped to their biggest apparent need.
Pick the ONE achievement from the candidate's background that best matches the job's core need.
Be specific: use numbers, names of systems, scale of impact. 2-3 sentences.

P3 — DIRECT ASK + ONE CULTURAL/STRATEGIC FIT SIGNAL
Close with a clear, confident ask for a conversation. Add one sentence about why you specifically
(clearance + analytics background, or engineering + data crossover) is the right combination.
1-2 sentences.

FORMAT: Plain text only. No "Dear Hiring Manager" header. No "Sincerely" footer.
Just the 3 paragraphs separated by blank lines.
Keep it under 220 words total.

─────────────────────────────────────────────

CANDIDATE PROFILE:
Name: {profile['personal']['name']}
Clearance: {profile['clearance']['level']} ({profile['clearance']['status']})
Current: {profile['experience'][0]['title']} at {profile['experience'][0]['company']}

Key achievements:
{chr(10).join('• ' + a for a in profile['experience'][0]['highlights'])}

Education: {profile['education'][0]['degree']}, {profile['education'][0]['school']}

Skills: {', '.join(profile['skills']['primary'] + profile['skills']['secondary'][:3])}
Languages: {', '.join(profile['personal']['languages'])}

─────────────────────────────────────────────

JOB:
Title: {job.get('title')}
Company: {job.get('company')}
Location: {job.get('location', 'N/A')}
Requires clearance: {'Yes' if job.get('requires_clearance') else 'No'}
Description excerpt:
{(job.get('description') or '')[:2000]}

{company_context}

─────────────────────────────────────────────

{tone_instructions}

Write the cover letter now:
"""

    response = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=500,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": prompt}]
    )

    return response.content[0].text.strip()


def generate_followup_email(job: dict, application: dict, day: int = 1) -> str:
    """Generate a follow-up email for an application with no response."""
    profile = load_profile()
    client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])

    if day == 1:
        tone = "Brief and professional. Express continued interest. Reference the specific role. Ask if they need anything additional. Under 80 words."
    else:
        tone = "Very brief final follow-up. Mention you remain interested. Offer to connect at their convenience. Under 50 words."

    prompt = f"""
Write a follow-up email for a job application.

Applicant: {profile['personal']['name']}
Applied for: {job.get('title')} at {job.get('company')}
Days since applied: {day * 5}
Follow-up number: {day}

Instructions: {tone}

Output only the email body — no subject line, no greeting, no signature.
"""
    response = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=150,
        messages=[{"role": "user", "content": prompt}]
    )
    return response.content[0].text.strip()


def generate_thank_you(job: dict, interviewer_name: str,
                       interview_notes: str = "") -> str:
    """Generate a post-interview thank-you note."""
    profile = load_profile()
    client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])

    prompt = f"""
Write a post-interview thank-you email.

Applicant: {profile['personal']['name']}
Role: {job.get('title')} at {job.get('company')}
Interviewer: {interviewer_name}
Interview notes (topics discussed): {interview_notes or 'Not provided'}

Instructions: 3-4 sentences. Reference something specific from the interview if notes provided.
Restate enthusiasm and fit. Under 100 words. Output only the email body.
"""
    response = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=200,
        messages=[{"role": "user", "content": prompt}]
    )
    return response.content[0].text.strip()


def generate_interview_prep(job: dict, company_intel: dict | None = None) -> dict:
    """Generate a full interview prep package for a job."""
    profile = load_profile()
    client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])

    prompt = f"""
Generate an interview prep package as JSON for this candidate and role.

Candidate: {profile['personal']['name']}
Background: {profile['experience'][0]['title']} at {profile['experience'][0]['company']},
Active Secret Clearance, B.S. Mechanical Engineering, SQL/Tableau/Oracle expertise
Key achievements: {'; '.join(profile['experience'][0]['highlights'][:3])}

Role: {job.get('title')} at {job.get('company')}
Description: {(job.get('description') or '')[:1500]}

Return ONLY valid JSON:
{{
  "company_brief": "<3-4 sentences: what the company does, why it matters, recent news>",
  "likely_questions": [
    "<behavioral question 1>",
    "<behavioral question 2>",
    "<technical question 1>",
    "<technical question 2>",
    "<situational question>"
  ],
  "talking_points": [
    {{
      "question_theme": "<e.g., 'data automation'>",
      "star_answer": "<Situation/Task/Action/Result using candidate's real achievements>"
    }}
  ],
  "salary_intel": "<what this role typically pays based on title, company, location>",
  "prep_checklist": ["<item 1>", "<item 2>", "<item 3>"]
}}
"""
    response = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=1200,
        messages=[{"role": "user", "content": prompt}]
    )
    raw = response.content[0].text.strip()
    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]
    return json.loads(raw.strip())
