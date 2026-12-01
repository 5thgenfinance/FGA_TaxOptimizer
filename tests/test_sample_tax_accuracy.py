"""Re-derive every printed amount in the sample returns from its components with tests/sample_tax.py."""
import pytest

from tests import sample_returns as sr
from tests import sample_tax as tax


def derive(case):
    p, status, year = case["amounts"], case["status"], case["year"]
    other = sum(p.get(k, 0) for k in ("wages", "int", "od", "ira_t", "pen_t", "cg", "ai"))
    ss_taxable = tax.taxable_social_security(p["ss_g"], other, status) if p.get("ss_g") else 0
    income = other + ss_taxable
    standard = tax.STANDARD[(year, status)] + case["aged"] * tax.AGED_ADD.get((year, status), 0)
    itemized = case.get("sched_a", {}).get("total", 0)
    deduction = max(standard, itemized)
    senior = tax.senior_deduction_2025(income, status, case["aged"]) if year == 2025 and case["aged"] else 0
    qbi = round(0.2 * case.get("reit_dividends", 0))
    taxable = max(0, income - deduction - qbi - senior)
    sched_d = case.get("sched_d")
    net_gain = min(sched_d["lt"], sched_d["total"]) if sched_d else 0
    total_tax = tax.qdcg_tax(year, status, taxable, p.get("qd", 0), net_gain)
    paid = p.get("wh", 0) + p.get("est", 0)
    return dict(ss_t=ss_taxable, total_income=income, agi=income, ded=deduction, senior=senior, qbi=qbi,
                taxable=taxable, tax=total_tax, pay=paid)


@pytest.mark.parametrize("case", sr.CASES, ids=[c["name"] for c in sr.CASES])
def test_printed_amounts_match_the_derivation(case):
    got, p = derive(case), case["amounts"]
    assert got["total_income"] == p["total_income"] == p["agi"]
    assert got["ss_t"] == p.get("ss_t", 0)
    assert got["ded"] == p["ded"]
    assert got["senior"] == p.get("senior", 0)
    assert got["qbi"] == p.get("qbi", 0)
    assert got["taxable"] == p["taxable"]
    assert got["tax"] == p["tax"]
    assert got["pay"] == p["pay"]
    assert p["pay"] - p["tax"] == p.get("over", 0) - p.get("owe", 0)


@pytest.mark.parametrize("case", [c for c in sr.CASES if c.get("sched_a")], ids=lambda c: c["name"])
def test_schedule_a_adds_up_and_beats_the_standard_deduction(case):
    s = case["sched_a"]
    assert min(s["salt"], sr.salt_cap(case)) + s.get("mort", 0) + s.get("gifts", 0) + s.get("med", 0) == s["total"]
    standard = tax.STANDARD[(case["year"], case["status"])] + case["aged"] * tax.AGED_ADD[(case["year"], case["status"])]
    assert s["total"] > standard


@pytest.mark.parametrize("case", sr.CASES, ids=[c["name"] for c in sr.CASES])
def test_schedule_d_adds_up(case):
    s = case.get("sched_d")
    if s:
        st = s["st"]
        short = -int(st.strip("()").replace(",", "")) if isinstance(st, str) else st
        assert short + s["lt"] == s["total"] == case["amounts"]["cg"]
