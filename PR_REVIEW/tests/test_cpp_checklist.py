"""Tests for cpp_checklist."""
from cpp_checklist import C_CPP_CHECKLIST, get_flat_checklist, get_critical_checks


def test_has_10_categories():
    assert len(C_CPP_CHECKLIST) == 10


def test_all_have_priority():
    for cat, checks in C_CPP_CHECKLIST.items():
        for k, v in checks.items():
            assert v["priority"] in ("Critical", "High", "Medium", "Low")


def test_flat_checklist_not_empty():
    assert len(get_flat_checklist()) > 20


def test_critical_checks_exist():
    crit = get_critical_checks()
    assert len(crit) > 10
    assert all(c["priority"] in ("Critical", "High") for c in crit)
