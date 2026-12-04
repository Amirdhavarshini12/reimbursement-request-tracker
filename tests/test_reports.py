import csv
import pytest
from services.report_generator import ReportGenerator


@pytest.fixture
def expenses():
    return [
        {"id": 1, "date": "2026-01-10", "category": "Food", "amount": 500, "status": "Approved"},
        {"id": 2, "date": "2026-01-15", "category": "Travel", "amount": 1500, "status": "Pending"},
        {"id": 3, "date": "2026-02-10", "category": "Food", "amount": 12000, "status": "Rejected"}
    ]


def test_monthly_report(expenses):
    report = ReportGenerator(expenses)
    assert report.monthly_report() == {
        "2026-01": 2000.0,
        "2026-02": 12000.0
    }


def test_category_report(expenses):
    report = ReportGenerator(expenses)
    assert report.category_report() == {
        "Food": 12500.0,
        "Travel": 1500.0
    }


def test_detect_anomalies(expenses):
    report = ReportGenerator(expenses)
    assert len(report.detect_anomalies()) == 1


def test_generate_notifications(expenses):
    report = ReportGenerator(expenses)
    assert len(report.generate_notifications()) == 2

def test_export_csv(expenses, tmp_path):
    report = ReportGenerator(expenses)

    file_path = tmp_path / "report.csv"
    report.export_csv(file_path)

    assert file_path.exists()

    with open(file_path, "r") as file:
        rows = list(csv.DictReader(file))

    assert len(rows) == 3
