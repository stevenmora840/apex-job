"""
Offer comparison engine.
Calculates total compensation, compares offers, and generates negotiation scripts.
"""

import json
import os
from pathlib import Path
import anthropic

PROFILE_PATH = Path(__file__).parent.parent.parent / "config" / "profile.json"


def calculate_total_comp(offer: dict) -> dict:
    """
    Calculate annualized total compensation from an offer dict.

    offer = {
        "company": str,
        "title": str,
        "base_salary": int,
        "bonus_pct": float,         # e.g. 0.10 for 10%
        "equity_value": int,        # total value of equity grant
        "equity_vest_years": int,   # typically 4
        "signing_bonus": int,
        "benefits_value": int,      # estimated annual value (health, 401k match, etc.)
    }
    """
    base = offer.get("base_salary", 0)
    bonus = base * offer.get("bonus_pct", 0)
    equity_annual = offer.get("equity_value", 0) / max(offer.get("equity_vest_years", 4), 1)
    signing_annual = offer.get("signing_bonus", 0) / 2  # amortize over 2 years
    benefits = offer.get("benefits_value", 15000)  # default conservative estimate

    total_comp = base + bonus + equity_annual + signing_annual + benefits

    return {
        **offer,
        "bonus_amount": round(bonus),
        "equity_annual": round(equity_annual),
        "signing_annual": round(signing_annual),
        "benefits_value": benefits,
        "total_comp": round(total_comp),
        "total_comp_formatted": f"${total_comp:,.0f}",
    }


def compare_offers(offers: list[dict]) -> dict:
    """
    Compare multiple offers side-by-side.
    Returns a comparison dict with ranked offers.
    """
    computed = [calculate_total_comp(o) for o in offers]
    ranked = sorted(computed, key=lambda x: x["total_comp"], reverse=True)

    return {
        "ranked": ranked,
        "best_base": max(computed, key=lambda x: x.get("base_salary", 0)),
        "best_tc": ranked[0] if ranked else None,
        "best_equity": max(computed, key=lambda x: x.get("equity_value", 0)),
    }


def generate_negotiation_script(primary_offer: dict, competing_offer: dict | None = None,
                                  target_comp: int = 250000) -> str:
    """
    Generate a negotiation script using Claude API.

    primary_offer: the offer you want to negotiate
    competing_offer: a competing offer (if any) for leverage
    target_comp: your target total comp
    """
    client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])

    with open(PROFILE_PATH) as f:
        profile = json.load(f)

    competing_context = ""
    if competing_offer:
        comp = calculate_total_comp(competing_offer)
        competing_context = f"""
COMPETING OFFER:
  Company: {comp.get('company')}
  Base: ${comp.get('base_salary', 0):,}
  Total Comp: {comp.get('total_comp_formatted')}
"""

    primary = calculate_total_comp(primary_offer)
    gap = target_comp - primary["total_comp"]

    prompt = f"""
Write a negotiation script for a job offer.

CANDIDATE: {profile['personal']['name']}
Background: Active Secret Clearance, 4+ years NAVSEA Senior Data Analyst,
Mechanical Engineering degree, proven $100k+ savings in automation projects

PRIMARY OFFER TO NEGOTIATE:
  Company: {primary.get('company')}
  Role: {primary.get('title')}
  Base: ${primary.get('base_salary', 0):,}
  Bonus: {primary.get('bonus_pct', 0)*100:.0f}%
  Equity: ${primary.get('equity_value', 0):,} over {primary.get('equity_vest_years', 4)} years
  Total Comp: {primary.get('total_comp_formatted')}

{competing_context}

TARGET TOTAL COMP: ${target_comp:,}
GAP TO CLOSE: ${max(gap, 0):,}

Write a negotiation email + a phone call script. Be specific, confident, and professional.
Reference the candidate's clearance value and concrete impact. Include:
1. Email subject line
2. Email body (under 200 words)
3. Phone script talking points (bullet format)
4. Fallback ask (if they can't move on base, ask for signing bonus / extra equity)
"""
    response = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=800,
        messages=[{"role": "user", "content": prompt}]
    )
    return response.content[0].text.strip()


def print_offer_comparison(offers: list[dict]) -> None:
    """Pretty-print offer comparison to terminal."""
    comparison = compare_offers(offers)
    print("\n" + "=" * 60)
    print("OFFER COMPARISON")
    print("=" * 60)
    for i, offer in enumerate(comparison["ranked"], 1):
        print(f"\n#{i} {offer.get('company')} — {offer.get('title')}")
        print(f"  Base Salary:    ${offer.get('base_salary', 0):>10,}")
        print(f"  Annual Bonus:   ${offer.get('bonus_amount', 0):>10,}")
        print(f"  Equity/Year:    ${offer.get('equity_annual', 0):>10,}")
        print(f"  Benefits (est): ${offer.get('benefits_value', 0):>10,}")
        print(f"  ─────────────────────────")
        print(f"  Total Comp:     {offer.get('total_comp_formatted'):>11}")
    print("\n" + "=" * 60)
