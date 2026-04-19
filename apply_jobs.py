import os
os.environ['PYTHONDONTWRITEBYTECODE'] = '1'

from apex.database import get_connection
from apex.intelligence.cover_letter import generate_cover_letter
from apex.intelligence.company_intel import get_company_intel

# Get the 9 jobs at score 62
with get_connection() as conn:
    jobs = conn.execute('''
        SELECT id, title, company, match_score FROM jobs
        WHERE match_score = 62
        ORDER BY company
    ''').fetchall()

print(f"Preparing {len(jobs)} jobs for application...")
print("=" * 80)

success = 0
for job in jobs:
    job_dict = dict(job)
    company = job_dict['company']
    title = job_dict['title']
    
    print(f"\n{company:25} | {title[:45]}")
    
    try:
        # Get company intel
        company_intel = get_company_intel(company)
        print(f"  Company intel: Retrieved")
        
        # Determine resume variant
        resume_variant = "hybrid_me_data" if any(x in title.lower() for x in ["engineer", "logistics"]) else "tech_analytics"
        
        # Generate cover letter
        tone = "technical" if "engineer" in title.lower() or "logistics" in title.lower() else "direct"
        cover_letter = generate_cover_letter(job_dict, company_intel, tone=tone)
        print(f"  Cover letter: Generated")
        
        # Update database
        with get_connection() as conn:
            conn.execute('''
                UPDATE jobs 
                SET resume_variant = ?, 
                    match_rationale = ?
                WHERE id = ?
            ''', (resume_variant, cover_letter[:200], job_dict['id']))
            conn.commit()
        
        success += 1
        print(f"  Status: READY TO APPLY [{resume_variant}]")
        
    except Exception as e:
        print(f"  Error: {str(e)[:70]}")

print(f"\n" + "=" * 80)
print(f"Prepared: {success}/{len(jobs)} jobs ready to apply")

