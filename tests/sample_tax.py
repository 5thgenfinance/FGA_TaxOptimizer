"""Reference tax calculations for the synthetic sample returns (2023-2025). Rates and thresholds are from IRS
Rev. Proc. 2022-38 (2023), 2023-34 (2024) and 2024-40 as amended by P.L. 119-21 (2025). Federal regular tax only."""
from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal

BRACKETS = {
    (2023, "single"): [(11000, .10), (44725, .12), (95375, .22), (182100, .24), (231250, .32), (578125, .35), (None, .37)],
    (2023, "mfj"): [(22000, .10), (89450, .12), (190750, .22), (364200, .24), (462500, .32), (693750, .35), (None, .37)],
    (2024, "single"): [(11600, .10), (47150, .12), (100525, .22), (191950, .24), (243725, .32), (609350, .35), (None, .37)],
    (2024, "mfj"): [(23200, .10), (94300, .12), (201050, .22), (383900, .24), (487450, .32), (731200, .35), (None, .37)],
    (2025, "single"): [(11925, .10), (48475, .12), (103350, .22), (197300, .24), (250525, .32), (626350, .35), (None, .37)],
    (2025, "mfj"): [(23850, .10), (96950, .12), (206700, .22), (394600, .24), (501050, .32), (751600, .35), (None, .37)],
}
STANDARD = {(2023, "single"): 13850, (2023, "mfj"): 27700, (2024, "single"): 14600, (2024, "mfj"): 29200,
            (2025, "single"): 15750, (2025, "mfj"): 31500}
AGED_ADD = {(2024, "single"): 1950, (2024, "mfj"): 1550, (2025, "single"): 2000, (2025, "mfj"): 1600}
ZERO_TOP = {(2023, "single"): 44625, (2023, "mfj"): 89250, (2024, "single"): 47025, (2024, "mfj"): 94050,
            (2025, "single"): 48350, (2025, "mfj"): 96700}
FIFTEEN_TOP = {(2023, "single"): 492300, (2023, "mfj"): 553850, (2024, "single"): 518900, (2024, "mfj"): 583750,
               (2025, "single"): 533400, (2025, "mfj"): 600050}
SS_TIERS = {"single": (25000, 34000), "mfj": (32000, 44000)}


def _round(x) -> int:
    return int(Decimal(str(x)).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def bracket_tax(year: int, status: str, income: float) -> float:
    tax, lower = 0.0, 0
    for top, rate in BRACKETS[(year, status)]:
        if income <= lower:
            break
        upper = income if top is None else min(income, top)
        tax += (upper - lower) * rate
        lower = top if top is not None else lower
    return tax


def table_or_formula_tax(year: int, status: str, income: int) -> int:
    """Tax Table (midpoint of the $50 line) under $100,000; the rate schedule at or above it."""
    if income <= 0:
        return 0
    if income < 100000:
        if income < 3000:
            raise ValueError("sample incomes are above $3,000")
        mid = income - (income % 50) + 25
        return _round(bracket_tax(year, status, mid))
    return _round(bracket_tax(year, status, income))


def taxable_social_security(benefits: int, other_income: int, status: str, tax_exempt: int = 0) -> int:
    base, adjusted = SS_TIERS[status]
    combined = other_income + tax_exempt + benefits / 2
    if combined <= base:
        return 0
    tier1 = min(benefits / 2, (min(combined, adjusted) - base) / 2)
    tier2 = max(0.0, combined - adjusted) * 0.85
    return _round(min(0.85 * benefits, tier1 + tier2))


def qdcg_tax(year: int, status: str, taxable: int, qualified_dividends: int, net_cap_gain: int) -> int:
    """Qualified Dividends and Capital Gain Tax Worksheet; lesser of the worksheet tax and the regular tax."""
    preferential = min(max(qualified_dividends + max(net_cap_gain, 0), 0), taxable)
    ordinary = taxable - preferential
    zero_top, fifteen_top = ZERO_TOP[(year, status)], FIFTEEN_TOP[(year, status)]
    zero_part = max(0, min(taxable, zero_top) - ordinary)
    zero_part = min(zero_part, preferential)
    fifteen_part = max(0, min(taxable, fifteen_top) - max(ordinary, zero_top))
    fifteen_part = min(fifteen_part, preferential - zero_part)
    twenty_part = preferential - zero_part - fifteen_part
    worksheet = (table_or_formula_tax(year, status, ordinary)
                 + _round(0.15 * fifteen_part) + _round(0.20 * twenty_part))
    return min(worksheet, table_or_formula_tax(year, status, taxable))


def senior_deduction_2025(magi: int, status: str, eligible: int = 1) -> int:
    threshold = 75000 if status == "single" else 150000
    return max(0, _round(6000 * eligible - 0.06 * max(0, magi - threshold)))
