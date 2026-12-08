"""
test_employee.py - Test cases for the Employee module (Akanksha)

Put this file in the 'tests' folder of the project.
Run from the project root folder:

    python -m unittest tests.test_employee -v
or
    python -m unittest discover -s tests -v

The tests use a temporary folder, so your real data files are NOT changed.
"""

import os
import shutil
import sys
import tempfile
import unittest

# Make sure the project root folder is on the path (so imports work)
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import employee
from employee import Employee
from storage.json_storage import JSONStorage

RECEIPT = {
    "merchant_name": "Cafe Coffee Day",
    "receipt_date": "2026-12-02",
    "receipt_number": "R-100",
}


class EmployeeModuleTests(unittest.TestCase):

    def setUp(self):
        """Use temporary storage files for every test."""
        self.folder = tempfile.mkdtemp()
        employee.employees_db = JSONStorage(os.path.join(self.folder, "users.json"))
        employee.trips_db = JSONStorage(os.path.join(self.folder, "trips.json"))
        employee.claims_db = JSONStorage(os.path.join(self.folder, "reimbursements.json"))
        employee.receipts_db = JSONStorage(os.path.join(self.folder, "receipts.json"))

        self.emp = Employee.register("Akanksha", "akanksha@test.com", "password123", "IT")
        self.trip = self.emp.create_trip("Pune Visit", "Pune", "2026-12-01", "2026-12-05", 5000)

    def tearDown(self):
        shutil.rmtree(self.folder, ignore_errors=True)

    def make_claim(self, amount=300, description="Lunch", receipt=None):
        return self.emp.submit_claim(self.trip.trip_id, "Food", amount, description, receipt)

    def approve_claim(self, claim_id):
        """Pretend the manager approved the claim (changes the saved record)."""
        record = employee.claims_db.get_record_by_id(claim_id, "claim_id")
        record["status"] = "Approved"
        record["payment_status"] = "Pending"
        employee.claims_db.update_record(claim_id, record, "claim_id")

    # ---------- Test 1: registration ----------
    def test_01_register_saves_employee(self):
        saved = employee.employees_db.get_record_by_id(self.emp.user_id, "user_id")
        self.assertIsNotNone(saved)
        self.assertEqual(saved["email"], "akanksha@test.com")
        self.assertEqual(saved["role"], "employee")
        self.assertNotEqual(saved["password_hash"], "password123")  # not plain text

    # ---------- Test 2: registration errors ----------
    def test_02_register_rejects_duplicate_email_and_short_password(self):
        with self.assertRaises(ValueError):
            Employee.register("Other", "akanksha@test.com", "password123")
        with self.assertRaises(ValueError):
            Employee.register("Other", "other@test.com", "short")

    # ---------- Test 3: login ----------
    def test_03_login_correct_and_wrong_password(self):
        logged_in = Employee.login("akanksha@test.com", "password123")
        self.assertEqual(logged_in.user_id, self.emp.user_id)
        with self.assertRaises(ValueError):
            Employee.login("akanksha@test.com", "wrongpassword")

    # ---------- Test 4: trips ----------
    def test_04_create_trip_and_reject_bad_dates(self):
        self.assertEqual(len(self.emp.get_my_trips()), 1)
        with self.assertRaises(ValueError):
            self.emp.create_trip("Bad", "Goa", "2026-12-10", "2026-12-01", 1000)
        with self.assertRaises(ValueError):
            self.emp.create_trip("Bad", "Goa", "2026-12-01", "2026-12-05", -50)

    # ---------- Test 5: closed trip ----------
    def test_05_cannot_submit_claim_on_closed_trip(self):
        self.emp.close_trip(self.trip.trip_id)
        with self.assertRaises(ValueError):
            self.make_claim()

    # ---------- Test 6: submit claim ----------
    def test_06_submit_claim_starts_as_pending(self):
        claim = self.make_claim(amount=450)
        self.assertEqual(claim.status, "Pending")
        self.assertEqual(claim.payment_status, "Not Applicable")
        self.assertEqual(claim.amount, 450.0)
        self.assertEqual(len(self.emp.get_my_claims()), 1)

    # ---------- Test 7: invalid claim ----------
    def test_07_invalid_claim_is_rejected(self):
        with self.assertRaises(ValueError):
            self.make_claim(amount=-10)
        with self.assertRaises(ValueError):
            self.make_claim(amount="abc")
        with self.assertRaises(ValueError):
            self.emp.submit_claim(self.trip.trip_id, "", 100, "No category")
        self.assertEqual(len(self.emp.get_my_claims()), 0)  # nothing saved

    # ---------- Test 8: receipt ----------
    def test_08_claim_with_receipt_saves_receipt(self):
        claim = self.make_claim(receipt=RECEIPT)
        receipts = employee.receipts_db.load_data()
        self.assertEqual(len(receipts), 1)
        self.assertEqual(receipts[0]["claim_id"], claim.claim_id)
        self.assertEqual(receipts[0]["amount"], claim.amount)

    def test_09_bad_receipt_date_saves_nothing(self):
        bad = dict(RECEIPT, receipt_date="02-12-2026")
        with self.assertRaises(ValueError):
            self.make_claim(receipt=bad)
        self.assertEqual(len(self.emp.get_my_claims()), 0)
        self.assertEqual(len(employee.receipts_db.load_data()), 0)

    # ---------- Test 10: multiple claims ----------
    def test_10_submit_multiple_claims_keeps_valid_ones(self):
        submitted, errors = self.emp.submit_multiple_claims(self.trip.trip_id, [
            {"category": "Food", "amount": 200, "description": "Dinner"},
            {"category": "Taxi", "amount": 0, "description": "Cab"},          # bad
            {"category": "Hotel", "amount": 1500, "description": "Stay"},
        ])
        self.assertEqual(len(submitted), 2)
        self.assertEqual(len(errors), 1)
        self.assertEqual(len(self.emp.get_my_claims()), 2)

    # ---------- Test 11: edit ----------
    def test_11_edit_pending_claim(self):
        claim = self.make_claim(amount=300)
        self.emp.edit_claim(claim.claim_id, amount=350, description="Team lunch")
        saved = employee.claims_db.get_record_by_id(claim.claim_id, "claim_id")
        self.assertEqual(saved["amount"], 350.0)
        self.assertEqual(saved["description"], "Team lunch")

    def test_12_cannot_edit_or_delete_approved_claim(self):
        claim = self.make_claim()
        self.approve_claim(claim.claim_id)
        with self.assertRaises(ValueError):
            self.emp.edit_claim(claim.claim_id, amount=999)
        with self.assertRaises(ValueError):
            self.emp.delete_claim(claim.claim_id)

    # ---------- Test 13: delete ----------
    def test_13_delete_pending_claim_also_removes_receipt(self):
        claim = self.make_claim(receipt=RECEIPT)
        self.emp.delete_claim(claim.claim_id)
        self.assertEqual(len(self.emp.get_my_claims()), 0)
        self.assertEqual(len(employee.receipts_db.load_data()), 0)

    # ---------- Test 14: search ----------
    def test_14_search_claims_by_keyword_and_status(self):
        self.make_claim(description="Airport taxi")
        second = self.make_claim(description="Client dinner")
        self.approve_claim(second.claim_id)

        self.assertEqual(len(self.emp.search_claims(keyword="taxi")), 1)
        self.assertEqual(len(self.emp.search_claims(status="Approved")), 1)
        self.assertEqual(len(self.emp.search_claims(status="Pending")), 1)
        self.assertEqual(len(self.emp.search_claims(keyword="nothing")), 0)

    # ---------- Test 15: status tracking ----------
    def test_15_track_status_and_summary(self):
        claim = self.make_claim()
        info = self.emp.track_claim_status(claim.claim_id)
        self.assertEqual(info["status"], "Pending")
        self.approve_claim(claim.claim_id)
        self.assertEqual(self.emp.track_claim_status(claim.claim_id)["status"], "Approved")
        self.assertEqual(self.emp.status_summary(), {"Approved": 1})

    # ---------- Test 16: privacy between employees ----------
    def test_16_employee_cannot_see_another_employees_claim(self):
        claim = self.make_claim()
        other = Employee.register("Monika", "monika@test.com", "password456", "HR")
        with self.assertRaises(ValueError):
            other.track_claim_status(claim.claim_id)
        with self.assertRaises(ValueError):
            other.delete_claim(claim.claim_id)
        self.assertEqual(len(other.get_my_claims()), 0)


if __name__ == "__main__":
    unittest.main()