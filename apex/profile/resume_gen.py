"""
Resume generator — produces 3 HTML/PDF resume variants from profile.json.
Variants: defense_analytics, tech_analytics, hybrid_me_data

Outputs to data/resumes/ as HTML (print-to-PDF from browser)
and optionally as PDF if weasyprint is installed.

Run: python -m apex.profile.resume_gen
"""

import json
from pathlib import Path

PROFILE_PATH = Path(__file__).parent.parent.parent / "config" / "profile.json"
OUTPUT_DIR = Path(__file__).parent.parent.parent / "data" / "resumes"

CSS = """
* { margin: 0; padding: 0; box-sizing: border-box; }
body { font-family: 'Georgia', serif; font-size: 10.5pt; color: #1a1a1a; line-height: 1.4;
       max-width: 8.5in; margin: 0 auto; padding: 0.6in 0.7in; }
h1 { font-size: 20pt; font-weight: bold; text-align: center; letter-spacing: 0.5px; }
.contact { text-align: center; font-size: 9pt; color: #444; margin-top: 4px; }
.contact a { color: #444; text-decoration: none; }
hr { border: none; border-top: 1px solid #999; margin: 8px 0; }
.section-title { font-size: 10pt; font-weight: bold; text-transform: uppercase;
                  letter-spacing: 1px; color: #333; margin-top: 12px; margin-bottom: 4px; }
.job { margin-bottom: 10px; }
.job-header { display: flex; justify-content: space-between; align-items: baseline; }
.job-title { font-weight: bold; font-size: 10.5pt; }
.job-date { font-size: 9.5pt; color: #555; white-space: nowrap; }
.job-company { font-size: 10pt; color: #333; font-style: italic; }
ul { margin-left: 16px; margin-top: 3px; }
li { margin-bottom: 2px; font-size: 10pt; }
.skills-row { font-size: 10pt; margin-bottom: 3px; }
.skills-row strong { font-weight: bold; }
.badge { display: inline-block; background: #1a3a5c; color: white; font-size: 8pt;
         padding: 1px 6px; border-radius: 3px; margin-left: 6px; vertical-align: middle; }
@media print { body { padding: 0.5in; } }
"""


def load_profile() -> dict:
    with open(PROFILE_PATH) as f:
        return json.load(f)


def _header(p: dict, show_clearance: bool = True) -> str:
    clearance_badge = '<span class="badge">SECRET CLEARANCE — ACTIVE</span>' if show_clearance else ''
    return f"""
<h1>{p['personal']['name']}{clearance_badge}</h1>
<p class="contact">
  {p['personal']['phone']} &nbsp;|&nbsp;
  <a href="mailto:{p['personal']['email']}">{p['personal']['email']}</a> &nbsp;|&nbsp;
  <a href="{p['personal']['linkedin']}">LinkedIn</a> &nbsp;|&nbsp;
  {p['personal']['location']}
</p>
<hr/>"""


def _education(p: dict) -> str:
    rows = "".join(f"""
    <div class="job-header">
      <span class="job-title">{e['degree']}</span>
      <span class="job-date">{e['year']}</span>
    </div>
    <div class="job-company">{e['school']} &mdash; {e['location']}</div>
    """ for e in p['education'])
    return f'<div class="section-title">Education</div><hr/>{rows}'


def _skills_defense(p: dict) -> str:
    sk = p['skills']
    return f"""
<div class="section-title">Technical Skills</div><hr/>
<div class="skills-row"><strong>Analytics & BI:</strong> {', '.join(sk['primary'])}</div>
<div class="skills-row"><strong>Engineering:</strong> {', '.join(sk['secondary'])}</div>
<div class="skills-row"><strong>Concepts:</strong> {', '.join(sk['concepts'][:5])}</div>
<div class="skills-row"><strong>Languages:</strong> Fluent in Spanish</div>
"""


def _skills_tech(p: dict) -> str:
    sk = p['skills']
    return f"""
<div class="section-title">Technical Skills</div><hr/>
<div class="skills-row"><strong>Data & Analytics:</strong> {', '.join(sk['primary'])}, {', '.join(sk['secondary'][:3])}</div>
<div class="skills-row"><strong>Concepts:</strong> Data Modeling, ETL/ELT Pipelines, KPI Development, Process Automation, Agile</div>
<div class="skills-row"><strong>Languages:</strong> SQL, MATLAB &nbsp;|&nbsp; Fluent Spanish</div>
"""


# ── Variant 1 — Defense Analytics ────────────────────────────────────────────

def render_defense_analytics(p: dict) -> str:
    exp = p['experience'][0]
    bullets_defense = [
        "Integrated and analyzed data from <strong>35+ disparate DoD systems</strong> (maintenance, modernization, weapon systems) to deliver unified readiness insights for Navy leadership (TYCOMs)",
        "Automated situational awareness reporting across <strong>40+ SQL data models</strong>, saving the US Navy <strong>100+ analyst hours annually</strong>",
        "Reduced maintenance delay days by <strong>15%</strong> through SQL-based automated monitoring pipelines and root-cause analysis",
        "Accelerated project delivery by <strong>&gt;25% per project</strong> by standardizing data handling and visualization processes",
        "Chaired Interface Control Working Groups (ICWGs) to document requirements and onboard new data sources across internal and external partners",
        "Delivered executive-ready dashboards and summaries to Navy leadership supporting strategic surge planning and operational decisions",
    ]
    edu_role = p['experience'][1]

    return f"""<!DOCTYPE html><html lang="en"><head><meta charset="UTF-8"/>
<title>Steven Mora — Defense Analytics Resume</title>
<style>{CSS}</style></head><body>
{_header(p, show_clearance=True)}
<div class="section-title">Professional Summary</div><hr/>
<p style="font-size:10pt; margin-bottom:8px;">
Senior Data Analyst and Project Lead with 4+ years automating large-scale analytics pipelines
for the US Navy. Active Secret Clearance. Proven track record delivering 100+ hour annual savings
through SQL-driven automation, executive dashboards, and cross-functional stakeholder leadership.
Mechanical Engineering foundation (Cal State LA) enabling systems-level thinking across complex defense programs.
</p>
<div class="section-title">Work Experience</div><hr/>
<div class="job">
  <div class="job-header">
    <span class="job-title">Senior Data Analyst &amp; Project Lead</span>
    <span class="job-date">Jul 2021 – Present</span>
  </div>
  <div class="job-company">NAVSEA – Acquisition &amp; Readiness Division (Secret Clearance) &mdash; Corona, CA</div>
  <ul>{''.join(f'<li>{b}</li>' for b in bullets_defense)}</ul>
</div>
<div class="job">
  <div class="job-header">
    <span class="job-title">Rocket Structural Design — Senior Capstone</span>
    <span class="job-date">Aug 2020 – May 2021</span>
  </div>
  <div class="job-company">Cal State LA College of Engineering</div>
  <ul>
    <li>Designed solid rocket fuselage using SolidWorks FEA (thermal, stress); validated with 1000 psi hydrostatic test</li>
    <li>Authored MATLAB code to validate Von Mises failure theory for structural analysis</li>
  </ul>
</div>
{_skills_defense(p)}
{_education(p)}
</body></html>"""


# ── Variant 2 — Tech Analytics ────────────────────────────────────────────────

def render_tech_analytics(p: dict) -> str:
    bullets_tech = [
        "Built and maintained <strong>40+ SQL data models</strong> automating situational awareness reporting — eliminated <strong>100+ hours/year</strong> of manual analysis",
        "Designed SQL-based monitoring pipelines for maintenance delay data; reduced delay days by <strong>15%</strong> through automated trend detection",
        "Integrated <strong>35+ disparate data sources</strong> into unified Tableau dashboards and executive reports tracking mission-critical KPIs",
        "Accelerated reporting delivery by <strong>&gt;25% per project</strong> by standardizing ETL processes and data visualization templates",
        "Deployed automated Oracle BI reporting solution in <strong>3 months</strong> by rapidly mastering new tooling against urgent business requirements",
        "Led cross-functional working groups to document data requirements, onboard new sources, and standardize data quality processes",
    ]
    return f"""<!DOCTYPE html><html lang="en"><head><meta charset="UTF-8"/>
<title>Steven Mora — Tech Analytics Resume</title>
<style>{CSS}</style></head><body>
{_header(p, show_clearance=False)}
<div class="section-title">Professional Summary</div><hr/>
<p style="font-size:10pt; margin-bottom:8px;">
Senior Data Analyst with 4+ years building automated analytics pipelines that eliminate manual
reporting overhead at scale. Expert in SQL, Tableau, and Oracle data infrastructure. Track record
of delivering 100+ hours of annual savings per automation project. Background in Mechanical Engineering
(Cal State LA) brings systems-level rigor to data architecture and problem-solving.
</p>
<div class="section-title">Work Experience</div><hr/>
<div class="job">
  <div class="job-header">
    <span class="job-title">Senior Data Analyst &amp; Project Lead</span>
    <span class="job-date">Jul 2021 – Present</span>
  </div>
  <div class="job-company">NAVSEA – Acquisition &amp; Readiness Division &mdash; Corona, CA</div>
  <ul>{''.join(f'<li>{b}</li>' for b in bullets_tech)}</ul>
</div>
<div class="job">
  <div class="job-header">
    <span class="job-title">Rocket Structural Design — Senior Capstone</span>
    <span class="job-date">Aug 2020 – May 2021</span>
  </div>
  <div class="job-company">Cal State LA College of Engineering</div>
  <ul>
    <li>SolidWorks FEA simulations (thermal, stress) and MATLAB validation for rocket fuselage structural design</li>
  </ul>
</div>
{_skills_tech(p)}
{_education(p)}
</body></html>"""


# ── Variant 3 — Hybrid ME + Data ─────────────────────────────────────────────

def render_hybrid_me_data(p: dict) -> str:
    bullets_hybrid = [
        "Applied engineering systems thinking to integrate <strong>35+ data sources</strong> into unified readiness analytics for Navy leadership",
        "Designed and automated 40+ SQL data models for operational reporting — delivering <strong>100+ hours/year</strong> in efficiency gains",
        "Led root-cause analysis using data pipelines to reduce maintenance delays by <strong>15%</strong> — bridging engineering operations and analytics",
        "Translated complex maintenance, inspection, and modernization data into executive dashboards driving strategic decision-making",
        "Chaired Interface Control Working Groups, applying engineering requirements discipline to data architecture and source integration",
    ]
    return f"""<!DOCTYPE html><html lang="en"><head><meta charset="UTF-8"/>
<title>Steven Mora — Hybrid ME + Data Resume</title>
<style>{CSS}</style></head><body>
{_header(p, show_clearance=True)}
<div class="section-title">Professional Summary</div><hr/>
<p style="font-size:10pt; margin-bottom:8px;">
Mechanical Engineer turned Senior Data Analyst with 4 years of applied analytics at NAVSEA.
Active Secret Clearance. Combines engineering rigor (Cal State LA B.S. ME, SolidWorks FEA, MATLAB)
with advanced SQL/Tableau analytics to bridge technical and operational disciplines.
Proven ability to automate complex reporting across multi-system defense environments.
</p>
<div class="section-title">Work Experience</div><hr/>
<div class="job">
  <div class="job-header">
    <span class="job-title">Senior Data Analyst &amp; Project Lead</span>
    <span class="job-date">Jul 2021 – Present</span>
  </div>
  <div class="job-company">NAVSEA – Acquisition &amp; Readiness Division (Secret Clearance) &mdash; Corona, CA</div>
  <ul>{''.join(f'<li>{b}</li>' for b in bullets_hybrid)}</ul>
</div>
<div class="job">
  <div class="job-header">
    <span class="job-title">Rocket Structural Design Engineer — Senior Capstone</span>
    <span class="job-date">Aug 2020 – May 2021</span>
  </div>
  <div class="job-company">Cal State LA College of Engineering</div>
  <ul>
    <li>Designed solid rocket fuselage: SolidWorks FEA (thermal, stress), MATLAB Von Mises validation, 1000 psi hydrostatic test</li>
    <li>Defined acceptance criteria for machinists; authored technical documentation for fabrication</li>
  </ul>
</div>
<div class="section-title">Technical Skills</div><hr/>
<div class="skills-row"><strong>Analytics:</strong> SQL, Tableau, Tableau Prep, Oracle DW, Oracle BI, GitHub</div>
<div class="skills-row"><strong>Engineering:</strong> SolidWorks, CATIA, MATLAB, LabView, FEA (thermal, structural)</div>
<div class="skills-row"><strong>Concepts:</strong> Systems Architecture, Data Integration, Agile PM, KPI Development</div>
<div class="skills-row"><strong>Languages:</strong> Fluent Spanish</div>
{_education(p)}
</body></html>"""


def generate_all() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    p = load_profile()

    variants = {
        "defense_analytics": render_defense_analytics,
        "tech_analytics": render_tech_analytics,
        "hybrid_me_data": render_hybrid_me_data,
    }

    for name, fn in variants.items():
        html = fn(p)
        html_path = OUTPUT_DIR / f"{name}.html"
        html_path.write_text(html, encoding="utf-8")
        print(f"  ✓ {name}.html written")

        # Try PDF via weasyprint (optional)
        try:
            from weasyprint import HTML
            pdf_path = OUTPUT_DIR / f"{name}.pdf"
            HTML(string=html).write_pdf(str(pdf_path))
            print(f"  ✓ {name}.pdf generated")
        except ImportError:
            print(f"  ℹ  {name}.pdf skipped (install weasyprint for PDF output)")
        except Exception as e:
            print(f"  ✗  {name}.pdf failed: {e}")

    print(f"\nResumes saved to: {OUTPUT_DIR}")
    print("To save as PDF: open each .html in Chrome → Print → Save as PDF")


if __name__ == "__main__":
    generate_all()
