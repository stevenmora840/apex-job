#!/usr/bin/env python3
"""Generate LinkedIn Easy Apply Companion HTML"""

import sqlite3
import json
from pathlib import Path

conn = sqlite3.connect('data/apex_job.db')
conn.row_factory = sqlite3.Row
cursor = conn.cursor()

cursor.execute("""
    SELECT j.company, j.title, j.url, j.match_score, j.resume_variant, a.cover_letter
    FROM applications a
    INNER JOIN jobs j ON a.job_id = j.id
    WHERE j.match_score >= 57
    ORDER BY j.match_score DESC
""")

jobs = [dict(row) for row in cursor.fetchall()]
conn.close()

# Create jobs JSON
jobs_json = json.dumps([{
    'company': j['company'],
    'title': j['title'],
    'url': j['url'],
    'match_score': j['match_score'],
    'resume_variant': j['resume_variant'],
    'cover_letter': j['cover_letter']
} for j in jobs])

# Create HTML
html = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>APEX Job - LinkedIn Easy Apply Companion</title>
    <style>
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}
        body {{
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            padding: 20px;
        }}
        .container {{ max-width: 1400px; margin: 0 auto; }}
        .header {{
            background: white;
            padding: 30px;
            border-radius: 12px;
            box-shadow: 0 4px 6px rgba(0,0,0,0.1);
            margin-bottom: 30px;
            text-align: center;
        }}
        .header h1 {{ color: #333; font-size: 28px; margin-bottom: 10px; }}
        .header p {{ color: #666; font-size: 16px; }}
        .stats {{
            display: flex;
            gap: 20px;
            justify-content: center;
            margin-top: 20px;
        }}
        .stat {{
            background: #f5f5f5;
            padding: 15px 25px;
            border-radius: 8px;
            text-align: center;
        }}
        .stat-num {{ font-size: 24px; font-weight: bold; color: #667eea; }}
        .stat-label {{ font-size: 12px; color: #999; margin-top: 5px; }}
        .jobs-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(350px, 1fr));
            gap: 20px;
        }}
        .job-card {{
            background: white;
            border-radius: 12px;
            overflow: hidden;
            box-shadow: 0 4px 12px rgba(0,0,0,0.1);
            transition: transform 0.2s, box-shadow 0.2s;
        }}
        .job-card:hover {{ transform: translateY(-4px); box-shadow: 0 8px 20px rgba(0,0,0,0.15); }}
        .job-card.applied {{ opacity: 0.7; border: 2px solid #4CAF50; }}
        .job-header {{
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 20px;
            position: relative;
        }}
        .job-number {{
            position: absolute;
            top: 15px;
            right: 15px;
            background: rgba(255,255,255,0.2);
            width: 32px;
            height: 32px;
            border-radius: 50%;
            display: flex;
            align-items: center;
            justify-content: center;
            font-weight: bold;
        }}
        .job-company {{ font-size: 14px; opacity: 0.9; }}
        .job-title {{ font-size: 18px; font-weight: bold; margin: 8px 0 0 0; }}
        .job-score {{
            display: inline-block;
            background: rgba(255,255,255,0.3);
            padding: 4px 12px;
            border-radius: 20px;
            font-size: 12px;
            margin-top: 10px;
        }}
        .job-body {{ padding: 20px; }}
        .variant-badge {{
            display: inline-block;
            background: #f0f0f0;
            color: #333;
            padding: 6px 12px;
            border-radius: 20px;
            font-size: 12px;
            margin-bottom: 15px;
        }}
        .cover-letter {{
            background: #f9f9f9;
            border-left: 4px solid #667eea;
            padding: 15px;
            border-radius: 4px;
            margin-bottom: 15px;
            font-size: 13px;
            line-height: 1.6;
            color: #333;
            max-height: 200px;
            overflow-y: auto;
        }}
        .button-group {{ display: flex; gap: 10px; }}
        .btn {{
            flex: 1;
            padding: 12px 16px;
            border: none;
            border-radius: 8px;
            font-weight: 600;
            cursor: pointer;
            transition: all 0.2s;
            font-size: 14px;
        }}
        .btn-apply {{ background: #667eea; color: white; }}
        .btn-apply:hover {{ background: #5568d3; }}
        .btn-copy {{ background: #f0f0f0; color: #333; }}
        .btn-copy:hover {{ background: #e0e0e0; }}
        .btn-apply.applied {{ background: #4CAF50; }}
        .instructions {{
            background: white;
            padding: 20px;
            border-radius: 12px;
            margin-bottom: 30px;
            box-shadow: 0 4px 6px rgba(0,0,0,0.1);
        }}
        .instructions h2 {{ color: #333; margin-bottom: 15px; font-size: 18px; }}
        .instructions ol {{ margin-left: 20px; color: #666; line-height: 1.8; }}
        .instructions li {{ margin-bottom: 10px; }}
        .progress-bar {{ height: 6px; background: #e0e0e0; border-radius: 3px; margin-top: 15px; overflow: hidden; }}
        .progress-fill {{ height: 100%; background: linear-gradient(90deg, #667eea 0%, #764ba2 100%); border-radius: 3px; transition: width 0.3s; }}
        .copied-notify {{ position: fixed; bottom: 20px; right: 20px; background: #4CAF50; color: white; padding: 15px 20px; border-radius: 8px; box-shadow: 0 4px 12px rgba(0,0,0,0.2); display: none; z-index: 1000; }}
        .timer {{ position: fixed; bottom: 20px; left: 20px; background: white; padding: 15px 20px; border-radius: 8px; box-shadow: 0 4px 12px rgba(0,0,0,0.2); font-weight: bold; color: #667eea; }}
    </style>
</head>
<body>
    <div class="timer">Time: <span id="timer">0:00</span></div>
    <div class="copied-notify" id="notify">Cover letter copied!</div>

    <div class="container">
        <div class="header">
            <h1>APEX Job - LinkedIn Easy Apply Companion</h1>
            <p>Rapid guided application to your 9 best-matched jobs</p>
            <div class="stats">
                <div class="stat">
                    <div class="stat-num" id="total">9</div>
                    <div class="stat-label">Total Jobs</div>
                </div>
                <div class="stat">
                    <div class="stat-num" id="applied">0</div>
                    <div class="stat-label">Applied</div>
                </div>
                <div class="stat">
                    <div class="stat-num" id="remaining">9</div>
                    <div class="stat-label">Remaining</div>
                </div>
            </div>
            <div class="progress-bar">
                <div class="progress-fill" id="progress" style="width: 0%"></div>
            </div>
        </div>

        <div class="instructions">
            <h2>How to Apply (takes ~90 seconds per job):</h2>
            <ol>
                <li>Click <strong>"Open LinkedIn"</strong> button below</li>
                <li>LinkedIn page opens - click <strong>"Easy Apply"</strong> button</li>
                <li>Copy cover letter from the card (click <strong>"Copy Cover Letter"</strong>)</li>
                <li>Paste cover letter into the application form</li>
                <li>Attach your resume (filename shown on card)</li>
                <li>Review and click <strong>"Submit"</strong> on LinkedIn</li>
                <li>Mark as applied by clicking the button</li>
                <li>Repeat for next job!</li>
            </ol>
        </div>

        <div class="jobs-grid" id="jobsGrid"></div>
    </div>

    <script>
        const jobs = {jobs_json};
        let startTime = Date.now();
        let appliedJobs = new Set(JSON.parse(localStorage.getItem('appliedJobs') || '[]'));

        setInterval(() => {{
            const elapsed = Math.floor((Date.now() - startTime) / 1000);
            const mins = Math.floor(elapsed / 60);
            const secs = elapsed % 60;
            document.getElementById('timer').textContent = mins + ':' + (secs < 10 ? '0' : '') + secs;
        }}, 1000);

        const grid = document.getElementById('jobsGrid');
        jobs.forEach((job, idx) => {{
            const jobId = job.company.replace(/[^a-z0-9]/gi, '').toLowerCase();
            const isApplied = appliedJobs.has(jobId);

            const card = document.createElement('div');
            card.className = 'job-card' + (isApplied ? ' applied' : '');
            card.innerHTML = `
                <div class="job-header">
                    <div class="job-number">${{idx + 1}}</div>
                    <div class="job-company">${{job.company}}</div>
                    <div class="job-title">${{job.title}}</div>
                    <span class="job-score">Score: ${{job.match_score}}</span>
                </div>
                <div class="job-body">
                    <div class="variant-badge">Resume: ${{job.resume_variant}}</div>
                    <div class="cover-letter">${{job.cover_letter}}</div>
                    <div class="button-group">
                        <button class="btn btn-copy" onclick="copyCoverLetter(event)">Copy Letter</button>
                        <button class="btn btn-apply ${{isApplied ? 'applied' : ''}}" onclick="applyJob('${{job.url}}', '${{jobId}}', this)" id="btn-${{jobId}}">
                            ${{isApplied ? 'Applied' : 'Open LinkedIn'}}
                        </button>
                    </div>
                </div>
            `;
            grid.appendChild(card);
        }});

        function copyCoverLetter(event) {{
            const coverLetterDiv = event.target.parentElement.querySelector('.cover-letter');
            const text = coverLetterDiv.textContent;
            navigator.clipboard.writeText(text);
            const notify = document.getElementById('notify');
            notify.style.display = 'block';
            setTimeout(() => notify.style.display = 'none', 2000);
        }}

        function applyJob(url, jobId, btn) {{
            window.open(url, '_blank');
            setTimeout(() => {{
                appliedJobs.add(jobId);
                localStorage.setItem('appliedJobs', JSON.stringify([...appliedJobs]));
                btn.textContent = 'Applied';
                btn.classList.add('applied');
                btn.parentElement.parentElement.parentElement.classList.add('applied');
                updateProgress();
            }}, 500);
        }}

        function updateProgress() {{
            const total = jobs.length;
            const applied = appliedJobs.size;
            document.getElementById('applied').textContent = applied;
            document.getElementById('remaining').textContent = total - applied;
            document.getElementById('progress').style.width = (applied / total * 100) + '%';
        }}

        updateProgress();
    </script>
</body>
</html>"""

# Write to file
output_path = Path("linkedin_apply_companion.html")
with open(output_path, 'w', encoding='utf-8') as f:
    f.write(html)

print(f"Created: {output_path.absolute()}")
print(f"\nTo use:")
print(f"  1. Open this file in your browser")
print(f"  2. Follow the on-screen instructions")
print(f"  3. Progress is saved automatically")
