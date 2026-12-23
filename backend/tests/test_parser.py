import pytest

from app.parser import parse_results
from app.summary import rule_summary


@pytest.mark.parametrize(
    "line, name, value, unit, low, high, status",
    [
        ("Hemoglobin 11.2 g/dL 13.0 - 17.0", "Hemoglobin", 11.2, "g/dL", 13, 17, "low"),
        ("Hemoglobin : 11.2 L g/dL 13.0-17.0", "Hemoglobin", 11.2, "g/dL", 13, 17, "low"),
        ("Vitamin B12    250   pg/mL   200 - 900", "Vitamin B12", 250, "pg/mL", 200, 900, "normal"),
        ("25 OH Vitamin D 18 ng/mL 30 - 100", "25 OH Vitamin D", 18, "ng/mL", 30, 100, "low"),
        ("Total Cholesterol 240 mg/dL < 200", "Total Cholesterol", 240, "mg/dL", None, 200, "high"),
        ("HDL Cholesterol 55 mg/dL > 40", "HDL Cholesterol", 55, "mg/dL", 40, None, "normal"),
        ("Platelet Count 2,50,000 /cumm 1,50,000 - 4,10,000", "Platelet Count", 250000, "/cumm", 150000, 410000, "normal"),
        ("Platelet Count 250 10^3/uL 150 - 410", "Platelet Count", 250, "10^3/uL", 150, 410, "normal"),
        ("HbA1c 6.1 % (4.0 - 5.6)", "HbA1c", 6.1, "%", 4, 5.6, "high"),
        ("TSH 2.5 0.4 - 4.0 mIU/L", "TSH", 2.5, "mIU/L", 0.4, 4, "normal"),
    ],
)
def test_result_lines(line, name, value, unit, low, high, status):
    assert parse_results(line) == [dict(name=name, value=value, unit=unit, low=low, high=high, status=status)]


@pytest.mark.parametrize(
    "line",
    ["Date 12 Jan 10-12-2026", "Phone 044 1234-5678", "Age 45 years 20 - 60", "Page 1 of 2", "Hemoglobin 11.2 g/dL"],
)
def test_other_lines_are_ignored(line):
    assert parse_results(line) == []


def test_value_on_the_limit_is_normal():
    assert parse_results("Sodium 145 mmol/L 135 - 145")[0]["status"] == "normal"


def test_summary_names_only_results_outside_range():
    text = rule_summary(parse_results("Hemoglobin 11.2 g/dL 13 - 17\nSodium 140 mmol/L 135 - 145"))
    assert "1 of 2" in text and "Hemoglobin is low" in text and "Sodium" not in text
