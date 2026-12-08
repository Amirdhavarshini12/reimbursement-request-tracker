"""
employee.py - Employee and Trip/Project Management module
Author: Akanksha

Uses Amirtha's core code:
    models/user.py            -> User
    models/reimbursement.py   -> Reimbursement
    models/receipt.py         -> Receipt
    storage/json_storage.py   -> JSONStorage
    services/validation.py    -> ValidationService

Features:
- Employee class (inherits from User)
- Employee registration and login
- Create and manage trips/projects
- Submit multiple expense claims
- Edit and delete pending claims
- Claim search and status tracking
"""

import hashlib
import uuid
from datetime import date

from models.user import User
from models.reimbursement import Reimbursement
from models.receipt import Receipt
from storage.json_storage import JSONStorage
from services.validation import ValidationService

# ---------------------------------------------------------------
# Storage files (same files that main.py uses, so the whole team
# shares the same data)
#   data/users.json           -> all users (employees saved here too)
#   data/reimbursements.json  -> claims
#   data/receipts.json        -> receipts
#   data/trips.json           -> trips/projects (new, from this module)
# ---------------------------------------------------------------
employees_db = JSONStorage("data/users.json")
trips_db = JSONStorage("data/trips.json")
claims_db = JSONStorage("data/reimbursements.json")
receipts_db = JSONStorage("data/receipts.json")


# ---------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------
def check_date(text):
    """Return a date object if text is YYYY-MM-DD, else raise ValueError."""
    try:
        return date.fromisoformat(str(text))
    except ValueError:
        raise ValueError("Date must be in YYYY-MM-DD format.")


def make_claim_id():
    """Make a unique claim ID like CLM-3F9A12BC."""
    existing = {c["claim_id"] for c in claims_db.load_data()}
    while True:
        new_id = "CLM-" + uuid.uuid4().hex[:8].upper()
        if new_id not in existing:
            return new_id


def make_receipt_id():
    existing = {r["receipt_id"] for r in receipts_db.load_data()}
    while True:
        new_id = "RCP-" + uuid.uuid4().hex[:8].upper()
        if new_id not in existing:
            return new_id


# ---------------------------------------------------------------
# Trip / Project class
# ---------------------------------------------------------------
class Trip:
    VALID_STATUSES = ("Active", "Closed")

    def __init__(self, trip_id, employee_id, name, destination,
                 start_date, end_date, budget, status="Active"):
        self.trip_id = str(trip_id)
        self.employee_id = str(employee_id)
        self.name = name.strip()
        self.destination = destination.strip()
        self.start_date = str(start_date)
        self.end_date = str(end_date)
        self.budget = float(budget)
        self.status = status
        self.validate_trip()

    def validate_trip(self):
        if not self.name:
            raise ValueError("Trip name is required.")
        start = check_date(self.start_date)
        end = check_date(self.end_date)
        if end < start:
            raise ValueError("End date cannot be before start date.")
        if self.budget <= 0:
            raise ValueError("Budget must be greater than zero.")
        if self.status not in self.VALID_STATUSES:
            raise ValueError("Trip status must be Active or Closed.")

    def to_dict(self):
        return {
            "trip_id": self.trip_id,
            "employee_id": self.employee_id,
            "name": self.name,
            "destination": self.destination,
            "start_date": self.start_date,
            "end_date": self.end_date,
            "budget": self.budget,
            "status": self.status,
        }


# ---------------------------------------------------------------
# Employee class
# ---------------------------------------------------------------
class Employee(User):
    def __init__(self, user_id, name, email, password,
                 department="", password_hash=None):
        # User checks the name, email, and password length (8+)
        super().__init__(user_id, name, email, password, role="employee")
        self._department = department.strip()
        # User.to_dict() does not save the password, so Employee keeps
        # a hashed copy of its own for login.
        self._password_hash = password_hash or self.hash_password(password)

    @property
    def department(self):
        return self._department

    @staticmethod
    def hash_password(password):
        return hashlib.sha256(password.encode()).hexdigest()

    def to_dict(self):
        data = super().to_dict()
        data["department"] = self._department
        data["password_hash"] = self._password_hash
        return data

    @classmethod
    def from_dict(cls, data):
        # The saved hash is 64 characters, so it passes User's length check.
        emp = cls(
            data["user_id"],
            data["name"],
            data["email"],
            data["password_hash"],
            data.get("department", ""),
            password_hash=data["password_hash"],
        )
        emp._created_at = data.get("created_at", emp._created_at)
        return emp

    # ------------------ Registration and login ------------------
    @classmethod
    def register(cls, name, email, password, department=""):
        """Create a new employee account and save it."""
        email_clean = email.strip().lower()
        if any(e.get("email") == email_clean for e in employees_db.load_data()):
            raise ValueError("This email is already registered.")

        user_id = "EMP-" + uuid.uuid4().hex[:6].upper()
        employee = cls(user_id, name, email, password, department)

        employees_db.add_record(employee, id_field="user_id")
        return employee

    @classmethod
    def login(cls, email, password):
        """Return the Employee if email and password match."""
        email = email.strip().lower()
        hashed = cls.hash_password(password)
        for e in employees_db.load_data():
            # Users added through main.py "Register User" have no saved
            # password hash, so only accounts made here can log in.
            if (e.get("role") == "employee" and e.get("email") == email
                    and e.get("password_hash") == hashed):
                return cls.from_dict(e)
        raise ValueError("Wrong email or password.")

    # ------------------ Trip / project management ------------------
    def create_trip(self, name, destination, start_date, end_date, budget):
        """Create a new trip/project for this employee."""
        trip_id = "TRP-" + uuid.uuid4().hex[:6].upper()
        trip = Trip(trip_id, self.user_id, name, destination,
                    start_date, end_date, budget)
        trips_db.add_record(trip, id_field="trip_id")
        return trip

    def get_my_trips(self):
        return [
            Trip(**t) for t in trips_db.load_data()
            if t["employee_id"] == self.user_id
        ]

    def update_trip(self, trip_id, **changes):
        """Change a trip. Allowed: name, destination, start_date,
        end_date, budget, status (Active/Closed)."""
        allowed = {"name", "destination", "start_date",
                   "end_date", "budget", "status"}
        for key in changes:
            if key not in allowed:
                raise ValueError(f"You cannot change '{key}'.")

        saved = trips_db.get_record_by_id(trip_id, id_field="trip_id")
        if saved is None or saved["employee_id"] != self.user_id:
            raise ValueError("Trip not found.")

        updated = Trip(**{**saved, **changes})  # checks the new values
        trips_db.update_record(trip_id, updated, id_field="trip_id")
        return updated

    def close_trip(self, trip_id):
        return self.update_trip(trip_id, status="Closed")

    def _get_active_trip(self, trip_id):
        for trip in self.get_my_trips():
            if trip.trip_id == trip_id:
                if trip.status != "Active":
                    raise ValueError("This trip is closed.")
                return trip
        raise ValueError("Trip not found.")

    # ------------------ Finding claims ------------------
    @staticmethod
    def _load_claims():
        return [Reimbursement(**item) for item in claims_db.load_data()]

    def _find_my_claim(self, claim_id):
        claim_id = str(claim_id).strip()
        ValidationService.validate_claim_exists(claim_id, claims_db.load_data())
        saved = claims_db.get_record_by_id(claim_id, id_field="claim_id")
        if saved is None or saved["employee_id"] != self.user_id:
            raise ValueError("Claim not found.")
        return Reimbursement(**saved)

    # ------------------ Submitting claims ------------------
    def submit_claim(self, trip_id, category, amount, description,
                     receipt=None):
        """Submit one claim (status starts as Pending).

        receipt is optional:
        {"merchant_name": "...", "receipt_date": "YYYY-MM-DD",
         "receipt_number": "...", "filename": "..."}   (filename optional)
        """
        ValidationService.validate_employee_exists(
            self.user_id, employees_db.load_data())
        ValidationService.validate_project_context(trip_id)
        ValidationService.validate_amount(amount)
        self._get_active_trip(trip_id)

        # Build the objects first so nothing is saved if one is invalid
        claim = Reimbursement(make_claim_id(), self.user_id, trip_id,
                              category, amount, description)

        receipt_obj = None
        if receipt:
            receipt_obj = Receipt(
                make_receipt_id(),
                claim.claim_id,
                receipt.get("merchant_name", ""),
                receipt.get("receipt_date", ""),
                amount,
                receipt.get("receipt_number", ""),
                receipt.get("filename"),
            )
            receipt_obj.check_receipt_information(claim.claim_id, claim.amount)
            ValidationService.validate_receipt_claim(
                receipt_obj.to_dict(), claim.to_dict())

        claims_db.add_record(claim, id_field="claim_id")
        if receipt_obj:
            receipts_db.add_record(receipt_obj, id_field="receipt_id")

        return claim

    def submit_multiple_claims(self, trip_id, claim_list):
        """Submit many claims at once.
        claim_list = [{"category": "Food", "amount": 500,
                       "description": "Lunch",
                       "receipt": {...}  (optional)}, ...]
        Returns (submitted_claims, errors)."""
        submitted, errors = [], []
        for i, item in enumerate(claim_list, start=1):
            try:
                claim = self.submit_claim(
                    trip_id,
                    item.get("category", ""),
                    item.get("amount", 0),
                    item.get("description", ""),
                    item.get("receipt"),
                )
                submitted.append(claim)
            except (ValueError, TypeError) as err:
                errors.append(f"Claim {i}: {err}")
        return submitted, errors

    # ------------------ Edit and delete pending claims ------------------
    def edit_claim(self, claim_id, **changes):
        """Edit category, amount, description or project_id of a
        PENDING claim."""
        allowed = {"category", "amount", "description", "project_id"}
        for key in changes:
            if key not in allowed:
                raise ValueError(f"You cannot change '{key}'.")

        claim = self._find_my_claim(claim_id)
        if claim.status != "Pending":
            raise ValueError("Only pending claims can be edited.")

        if "project_id" in changes:
            self._get_active_trip(changes["project_id"])

        claim.update_claim(**changes)  # Amirtha's method checks the values
        claims_db.update_record(claim.claim_id, claim, id_field="claim_id")
        return claim

    def delete_claim(self, claim_id):
        """Delete a PENDING claim (and its receipt)."""
        claim = self._find_my_claim(claim_id)
        if claim.status != "Pending":
            raise ValueError("Only pending claims can be deleted.")

        claims_db.delete_record(claim.claim_id, id_field="claim_id")

        for r in receipts_db.load_data():
            if r["claim_id"] == claim.claim_id:
                receipts_db.delete_record(r["receipt_id"], id_field="receipt_id")
        return True

    # ------------------ Search and status tracking ------------------
    def get_my_claims(self):
        return [c for c in self._load_claims() if c.employee_id == self.user_id]

    def search_claims(self, keyword="", status="", project_id="", category=""):
        """Search this employee's claims. Leave a filter empty to skip it."""
        results = []
        for c in self.get_my_claims():
            d = c.to_dict()
            if keyword:
                k = keyword.lower()
                if not (k in d["claim_id"].lower()
                        or k in d["description"].lower()
                        or k in d["category"].lower()):
                    continue
            if status and d["status"].lower() != status.lower():
                continue
            if project_id and d["project_id"] != project_id:
                continue
            if category and d["category"].lower() != category.lower():
                continue
            results.append(c)
        return results

    def track_claim_status(self, claim_id):
        """Return the approval status and payment status of one claim."""
        claim = self._find_my_claim(claim_id)
        return {
            "claim_id": claim.claim_id,
            "status": claim.status,
            "payment_status": claim.payment_status,
        }

    def status_summary(self):
        """Count of claims by status, e.g. {'Pending': 2, 'Approved': 1}."""
        summary = {}
        for c in self.get_my_claims():
            summary[c.status] = summary.get(c.status, 0) + 1
        return summary


# ---------------------------------------------------------------
# Simple menu to try the module (run: python employee.py)
# ---------------------------------------------------------------
def show_claims(claims):
    if not claims:
        print("No claims found.")
        return
    for c in claims:
        d = c.to_dict()
        print(f"{d['claim_id']} | {d['project_id']} | {d['category']} | "
              f"Rs.{d['amount']} | {d['status']} / {d['payment_status']} | "
              f"{d['description']}")


def ask_receipt():
    if input("Add receipt details? (y/n): ").strip().lower() != "y":
        return None
    return {
        "merchant_name": input("Merchant name: "),
        "receipt_date": input("Receipt date (YYYY-MM-DD): "),
        "receipt_number": input("Receipt number: "),
    }


def employee_menu(emp):
    while True:
        print(f"\n--- Welcome {emp.name} ---")
        print("1. Create trip/project")
        print("2. View my trips")
        print("3. Close a trip")
        print("4. Submit claim")
        print("5. Edit pending claim")
        print("6. Delete pending claim")
        print("7. Search claims")
        print("8. Track claim status")
        print("9. Logout")
        choice = input("Choose: ").strip()

        try:
            if choice == "1":
                trip = emp.create_trip(
                    input("Trip name: "), input("Destination: "),
                    input("Start date (YYYY-MM-DD): "),
                    input("End date (YYYY-MM-DD): "),
                    float(input("Budget: ")),
                )
                print("Trip created:", trip.trip_id)
            elif choice == "2":
                for t in emp.get_my_trips():
                    print(t.trip_id, t.name, t.status, "Budget:", t.budget)
            elif choice == "3":
                emp.close_trip(input("Trip ID: "))
                print("Trip closed.")
            elif choice == "4":
                claim = emp.submit_claim(
                    input("Trip ID: "), input("Category: "),
                    float(input("Amount: ")), input("Description: "),
                    ask_receipt(),
                )
                print("Claim submitted:", claim.claim_id)
            elif choice == "5":
                cid = input("Claim ID: ")
                field = input("Field (category/amount/description/project_id): ")
                value = input("New value: ")
                if field == "amount":
                    value = float(value)
                emp.edit_claim(cid, **{field: value})
                print("Claim updated.")
            elif choice == "6":
                emp.delete_claim(input("Claim ID: "))
                print("Claim deleted.")
            elif choice == "7":
                show_claims(emp.search_claims(
                    keyword=input("Keyword (or Enter): "),
                    status=input("Status (or Enter): "),
                ))
            elif choice == "8":
                print(emp.track_claim_status(input("Claim ID: ")))
            elif choice == "9":
                break
            else:
                print("Invalid choice.")
        except (ValueError, TypeError) as err:
            print("Error:", err)


def main():
    while True:
        print("\n=== Employee Portal ===")
        print("1. Register\n2. Login\n3. Exit")
        choice = input("Choose: ").strip()
        try:
            if choice == "1":
                emp = Employee.register(
                    input("Name: "), input("Email: "),
                    input("Password (8+ characters): "), input("Department: "),
                )
                print("Registered! Your ID:", emp.user_id)
            elif choice == "2":
                emp = Employee.login(input("Email: "), input("Password: "))
                employee_menu(emp)
            elif choice == "3":
                break
        except ValueError as err:
            print("Error:", err)


if __name__ == "__main__":
    main()