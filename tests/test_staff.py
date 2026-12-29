"""
test_staff.py - Test cases for the Manager / Finance portal (staff.py)

Put this file in the 'tests' folder of the project.
Run from the project root folder:

    python -m unittest tests.test_staff -v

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
import staff
from employee import Employee
from staff import StaffMember
from storage.json_storage import JSONStorage

RECEIPT = {
    "merchant_name": "Cafe Coffee Day",
    "receipt_date": "2026-12-02",
    "receipt_number": "R-100",
}


class StaffPortalTests(unittest.TestCase):

    def setUp(self):
        """Use the same temporary storage files for employee.py and staff.py."""
        self.folder = tempfile.mkdtemp()
        path = lambda name: os.path.join(self.folder, name)
        users = JSONStorage(path("users.json"))
        trips = JSONStorage(path("trips.json"))
        claims = JSONStorage(path("reimbursements.json"))
        receipts = JSONStorage(path("receipts.json"))
        approvals = JSONStorage(path("approvals.json"))

        employee.employees_db, employee.trips_db = users, trips
        employee.claims_db, employee.receipts_db = claims, receipts
        employee.approvals_db = approvals
        staff.users_db, staff.trips_db = users, trips
        staff.claims_db, staff.receipts_db = claims, receipts
        staff.approvals_db = approvals

        self.emp = Employee.register("Akanksha", "akanksha@test.com", "password123", "IT")
        self.trip = self.emp.create_trip("Pune Visit", "Pune", "2026-12-01",
                                         "2026-12-05", 5000, purpose="Client meeting")
        self.manager = StaffMember.register("Anusha", "anusha@test.com",
                                            "password123", "manager", "Operations")
        self.finance = StaffMember.register("Anustha", "anustha@test.com",
                                            "password123", "finance", "Finance")

    def tearDown(self):
        shutil.rmtree(self.folder, ignore_errors=True)

    def make_claim(self, amount=300, description="Lunch", receipt=None):
        return self.emp.submit_claim(self.trip.trip_id, "Food", amount, description, receipt)

    # ---------- Test 1: staff accounts ----------
    def test_01_register_and_login_staff(self):
        self.assertTrue(self.manager.user_id.startswith("MGR-"))
        self.assertTrue(self.finance.user_id.startswith("FIN-"))
        logged_in = StaffMember.login("anusha@test.com", "password123")
        self.assertEqual(logged_in.role, "manager")
        with self.assertRaises(ValueError):
            StaffMember.login("anusha@test.com", "wrongpassword")

    def test_02_employee_cannot_log_in_as_staff(self):
        with self.assertRaises(ValueError):
            StaffMember.login("akanksha@test.com", "password123")

    def test_03_staff_role_must_be_manager_or_finance(self):
        with self.assertRaises(ValueError):
            StaffMember.register("Boss", "boss@test.com", "password123", "employee")
        with self.assertRaises(ValueError):
            StaffMember.register("Anusha 2", "anusha@test.com", "password123", "manager")

    # ---------- Test 4: pending list ----------
    def test_04_pending_claims_are_listed(self):
        claim = self.make_claim()
        pending = self.manager.pending_claims()
        self.assertEqual([c.claim_id for c in pending], [claim.claim_id])

    # ---------- Test 5: approve ----------
    def test_05_approve_claim(self):
        claim = self.make_claim()
        self.manager.review_claim(claim.claim_id, "Approved")
        info = self.emp.track_claim_status(claim.claim_id)
        self.assertEqual(info["status"], "Approved")
        self.assertEqual(info["payment_status"], "Pending")
        self.assertEqual(self.manager.pending_claims(), [])
        history = self.manager.approval_history(claim.claim_id)
        self.assertEqual(history[0]["action"], "Approved")
        self.assertEqual(history[0]["staff_name"], "Anusha")

    # ---------- Test 6: reject ----------
    def test_06_reject_needs_a_reason(self):
        claim = self.make_claim()
        with self.assertRaises(ValueError):
            self.manager.review_claim(claim.claim_id, "Rejected", "   ")
        self.assertEqual(self.emp.track_claim_status(claim.claim_id)["status"], "Pending")

    def test_07_rejection_reason_is_visible_to_the_employee(self):
        claim = self.make_claim()
        self.manager.review_claim(claim.claim_id, "Rejected", "Receipt is not clear")
        info = self.emp.track_claim_status(claim.claim_id)
        self.assertEqual(info["status"], "Rejected")
        self.assertEqual(info["rejection_reason"], "Receipt is not clear")
        details = self.emp.view_claim_details(claim.claim_id)
        self.assertEqual(details["history"][0]["reason"], "Receipt is not clear")

    # ---------- Test 8: no second review ----------
    def test_08_claim_cannot_be_reviewed_twice(self):
        claim = self.make_claim()
        self.manager.review_claim(claim.claim_id, "Approved")
        with self.assertRaises(ValueError):
            self.manager.review_claim(claim.claim_id, "Rejected", "Changed my mind")

    def test_09_invalid_decision_and_unknown_claim(self):
        claim = self.make_claim()
        with self.assertRaises(ValueError):
            self.manager.review_claim(claim.claim_id, "Maybe")
        with self.assertRaises(ValueError):
            self.manager.review_claim("CLM-NOPE", "Approved")

    # ---------- Test 10: resubmit after rejection ----------
    def test_10_employee_can_resubmit_a_rejected_claim(self):
        claim = self.make_claim(amount=300)
        self.manager.review_claim(claim.claim_id, "Rejected", "Amount too high")
        new = self.emp.resubmit_claim(claim.claim_id, amount=250)
        self.assertEqual(new.status, "Pending")
        self.assertEqual(len(self.manager.pending_claims()), 1)

    # ---------- Test 11: payments ----------
    def test_11_only_finance_can_record_payment(self):
        claim = self.make_claim()
        self.manager.review_claim(claim.claim_id, "Approved")
        with self.assertRaises(ValueError):
            self.manager.record_payment(claim.claim_id)         # manager: not allowed
        self.assertEqual(len(self.finance.pending_payments()), 1)
        self.finance.record_payment(claim.claim_id)
        info = self.emp.track_claim_status(claim.claim_id)
        self.assertEqual(info["payment_status"], "Paid")
        self.assertEqual(self.finance.pending_payments(), [])

    def test_12_cannot_pay_unapproved_or_twice(self):
        claim = self.make_claim()
        with self.assertRaises(ValueError):
            self.finance.record_payment(claim.claim_id)         # still pending
        self.finance.review_claim(claim.claim_id, "Approved")
        self.finance.record_payment(claim.claim_id)
        with self.assertRaises(ValueError):
            self.finance.record_payment(claim.claim_id)         # already paid

    # ---------- Test 13: history ----------
    def test_13_history_keeps_every_decision_in_order(self):
        first = self.make_claim(description="Lunch")
        second = self.make_claim(description="Taxi")
        self.manager.review_claim(first.claim_id, "Approved")
        self.manager.review_claim(second.claim_id, "Rejected", "Not a business trip")
        self.finance.record_payment(first.claim_id)

        everything = self.manager.approval_history()
        self.assertEqual([r["action"] for r in everything], ["Approved", "Rejected", "Paid"])
        only_first = self.manager.approval_history(first.claim_id)
        self.assertEqual([r["action"] for r in only_first], ["Approved", "Paid"])

    # ---------- Test 14: duplicate receipt warning ----------
    def test_14_duplicate_receipt_number_gives_a_warning(self):
        first = self.make_claim(amount=300, description="Lunch", receipt=RECEIPT)
        second = self.make_claim(amount=450, description="Dinner", receipt=RECEIPT)
        warnings = self.manager.duplicate_receipt_warnings(second.claim_id)
        self.assertEqual(len(warnings), 1)
        self.assertIn(first.claim_id, warnings[0])
        self.assertEqual(self.manager.duplicate_receipt_warnings(first.claim_id)[0].count("R-100"), 1)

    def test_15_review_screen_data_has_employee_trip_and_receipt(self):
        claim = self.make_claim(receipt=RECEIPT)
        ctx = self.manager.claim_context(claim.claim_id)
        self.assertEqual(ctx["employee"], "Akanksha")
        self.assertEqual(ctx["trip"]["purpose"], "Client meeting")
        self.assertEqual(len(ctx["receipts"]), 1)
        self.assertEqual(ctx["warnings"], [])

    # ---------- Test 16: dashboard numbers ----------
    def test_16_dashboard_counts(self):
        a = self.make_claim(description="Lunch")
        b = self.make_claim(description="Taxi")
        self.make_claim(description="Hotel")
        self.manager.review_claim(a.claim_id, "Approved")
        self.manager.review_claim(b.claim_id, "Rejected", "No bill")
        self.assertEqual(self.manager.counts(),
                         {"pending": 1, "to_pay": 1, "approved": 1, "rejected": 1})


if __name__ == "__main__":
    unittest.main()