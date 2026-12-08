
import unittest
import tempfile
from pathlib import Path

from models.user import User
from models.reimbursement import Reimbursement
from models.receipt import Receipt
from storage.json_storage import JSONStorage
from services.validation import ValidationService


class TestSmartReimburseCore(unittest.TestCase):

    def test_user_creation(self):
        user = User(
            "U001", "Amirtha",
            "amirtha@example.com", "StrongPass123"
        )
        self.assertEqual(user.role, "employee")

    def test_invalid_user_password(self):
        with self.assertRaises(ValueError):
            User("U002", "Test", "test@example.com", "123")

    def test_reimbursement_creation(self):
        claim = Reimbursement(
            "R001", "U001", "TRIP001",
            "Travel", 2500, "Client meeting"
        )
        self.assertEqual(claim.status, "Pending")

    def test_invalid_reimbursement_amount(self):
        with self.assertRaises(ValueError):
            Reimbursement(
                "R002", "U001", "TRIP001",
                "Travel", -100, "Travel expense"
            )

    def test_receipt_creation(self):
        receipt = Receipt(
            "REC001", "R001", "ABC Travels",
            "2026-12-02", 2500, "INV001"
        )
        self.assertEqual(receipt.amount, 2500)

    def test_json_storage(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "test.json"
            storage = JSONStorage(path)

            storage.add_record(
                {"user_id": "U001", "name": "Amirtha"},
                "user_id"
            )

            self.assertIsNotNone(
                storage.get_record_by_id("U001", "user_id")
            )

            self.assertTrue(
                storage.update_record(
                    "U001",
                    {"user_id": "U001", "name": "Updated"},
                    "user_id"
                )
            )

            self.assertTrue(storage.delete_record("U001", "user_id"))

    def test_duplicate_id(self):
        with tempfile.TemporaryDirectory() as folder:
            storage = JSONStorage(Path(folder) / "test.json")

            storage.add_record({"id": "1"})

            with self.assertRaises(ValueError):
                storage.add_record({"id": "1"})

    def test_validation(self):
        self.assertTrue(
            ValidationService.validate_amount(500)
        )
        self.assertTrue(
            ValidationService.validate_project_context("TRIP001")
        )


if __name__ == "__main__":
    unittest.main()
