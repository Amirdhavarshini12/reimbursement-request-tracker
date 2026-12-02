
import csv
from collections import defaultdict
from datetime import datetime


class ReportGenerator:

    def __init__(self, expenses):
        self.expenses = expenses

    # 1. Generate monthly expense report
    def monthly_report(self):
        report = defaultdict(float)

        for expense in self.expenses:
            month = expense["date"][:7]
            report[month] += float(expense["amount"])

        return dict(report)

    # 2. Category-wise expense analysis
    def category_report(self):
        report = defaultdict(float)

        for expense in self.expenses:
            category = expense["category"]
            report[category] += float(expense["amount"])

        return dict(report)

    # 3. Export report to CSV
    def export_csv(self, filename):
        with open(filename, "w", newline="") as file:
            writer = csv.DictWriter(
                file,
                fieldnames=["date", "category", "amount"]
            )
            writer.writeheader()

            for expense in self.expenses:
                writer.writerow({
                    "date": expense["date"],
                    "category": expense["category"],
                    "amount": expense["amount"]
                })

        return "CSV exported successfully"

    # 4. Detect unusual expenses
    def detect_anomalies(self, limit=10000):
        anomalies = []

        for expense in self.expenses:
            if float(expense["amount"]) > limit:
                anomalies.append(expense)

        return anomalies

    # 5. Generate notifications
    def generate_notifications(self):
        notifications = []

        for expense in self.expenses:
            if expense.get("status") == "Approved":
                notifications.append(
                    f"Expense {expense.get('id', '')} approved"
                )
            elif expense.get("status") == "Rejected":
                notifications.append(
                    f"Expense {expense.get('id', '')} rejected"
                )

        return notifications

    # 6. Generate audit report
    def audit_report(self):
        records = []

        for expense in self.expenses:
            records.append({
                "id": expense.get("id", ""),
                "date": expense["date"],
                "amount": expense["amount"],
                "status": expense.get("status", "Pending")
            })

        return records
