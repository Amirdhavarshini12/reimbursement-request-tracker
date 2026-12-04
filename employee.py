"""
employee.py - Employee and Trip/Project Management module
Author: Akanksha

What this module does:
- Employee class (inherits from User)
- Employee registration and login
- Create and manage trips/projects
- Submit multiple expense claims
- Edit and delete pending claims
- Claim search and status tracking

IMPORTANT FOR INTEGRATION:
Amirtha's core module has the real User class, Reimbursement class and
JSON storage. The parts marked "TEMP" below are simple stand-ins so this
file runs on its own. When you integrate, delete the TEMP parts and
import her versions instead (and use her unique claim ID function).
"""

import json
import os
import uuid
import hashlib
from datetime import datetime

# ---------------------------------------------------------------
# TEMP: simple JSON storage (replace with Amirtha's storage module)
# ---------------------------------------------------------------
DATA_DIR = "data"


def load_data(filename):
    """Read a JSON file and return a list. Returns empty list if missing."""
    path = os.path.join(DATA_DIR, filename)
    if not os.path.exists(path):
        return []
    with open(path, "r") as f:
        try:
            return json.load(f)
        except json.JSONDecodeError:
            return []


def save_data(filename, data):
    """Write a list to a JSON file."""
    os.makedirs(DATA_DIR, exist_ok=True)
    path = os.path.join(DATA_DIR, filename)
    with open(path, "w") as f:
        json.dump(data, f, indent=4)


# ---------------------------------------------------------------
# TEMP: base User class (replace with Amirtha's User class)
# ---------------------------------------------------------------
class User:
    def __init__(self, user_id, name, email, password_hash, role):
        self.user_id = user_id
        self.name = name
        self.email = email
        self.password_hash = password_hash
        self.role = role

    def to_dict(self):
        return {
            "user_id": self.user_id,
            "name": self.name,
            "email": self.email,
            "password_hash": self.password_hash,
            "role": self.role,
        }


# ---------------------------------------------------------------
# Constants
# ---------------------------------------------------------------
EMPLOYEES_FILE = "employees.json"
TRIPS_FILE = "trips.json"
CLAIMS_FILE = "claims.json"

CATEGORIES = ["Travel", "Food", "Accommodation", "Transport", "Supplies", "Other"]
PENDING = "Pending"


def check_date(text):
    """Return a date object if text is YYYY-MM-DD, else raise ValueError."""
    try:
        return datetime.strptime(text, "%Y-%m-%d").date()
    except ValueError:
        raise ValueError("Date must be in YYYY-MM-DD format.")


def make_claim_id():
    """Make a unique claim ID like CLM-3F9A12BC.
    TEMP: use Amirtha's unique claim ID function when integrating."""
    existing = {c["claim_id"] for c in load_data(CLAIMS_FILE)}
    while True:
        new_id = "CLM-" + uuid.uuid4().hex[:8].upper()
        if new_id not in existing:
            return new_id


# ---------------------------------------------------------------
# Employee class
# ---------------------------------------------------------------
class Employee(User):
    def __init__(self, user_id, name, email, password_hash, department=""):
        super().__init__(user_id, name, email, password_hash, role="employee")
        self.department = department

    def to_dict(self):
        data = super().to_dict()
        data["department"] = self.department
        return data

    @classmethod
    def from_dict(cls, data):
        return cls(
            data["user_id"],
            data["name"],
            data["email"],
            data["password_hash"],
            data.get("department", ""),
        )

    # ------------------ Registration and login ------------------
    @staticmethod
    def hash_password(password):
        return hashlib.sha256(password.encode()).hexdigest()

    @classmethod
    def register(cls, name, email, password, department=""):
        """Create a new employee account and save it."""
        name = name.strip()
        email = email.strip().lower()

        if not name:
            raise ValueError("Name cannot be empty.")
        if "@" not in email or "." not in email:
            raise ValueError("Please enter a valid email.")
        if len(password) < 6:
            raise ValueError("Password must be at least 6 characters.")

        employees = load_data(EMPLOYEES_FILE)
        if any(e["email"] == email for e in employees):
            raise ValueError("This email is already registered.")

        user_id = "EMP-" + uuid.uuid4().hex[:6].upper()
        employee = cls(user_id, name, email, cls.hash_password(password), department)
        employees.append(employee.to_dict())
        save_data(EMPLOYEES_FILE, employees)
        return employee

    @classmethod
    def login(cls, email, password):
        """Return the Employee if email and password match, else raise error."""
        email = email.strip().lower()
        for e in load_data(EMPLOYEES_FILE):
            if e["email"] == email and e["password_hash"] == cls.hash_password(password):
                return cls.from_dict(e)
        raise ValueError("Wrong email or password.")

    # ------------------ Trip / project management ------------------
    def create_trip(self, name, destination, start_date, end_date, budget):
        """Create a new trip/project for this employee."""
        if not name.strip():
            raise ValueError("Trip name cannot be empty.")
        start = check_date(start_date)
        end = check_date(end_date)
        if end < start:
            raise ValueError("End date cannot be before start date.")
        if budget <= 0:
            raise ValueError("Budget must be more than 0.")

        trips = load_data(TRIPS_FILE)
        trip = {
            "trip_id": "TRP-" + uuid.uuid4().hex[:6].upper(),
            "employee_id": self.user_id,
            "name": name.strip(),
            "destination": destination.strip(),
            "start_date": start_date,
            "end_date": end_date,
            "budget": budget,
            "status": "Active",
        }
        trips.append(trip)
        save_data(TRIPS_FILE, trips)
        return trip

    def get_my_trips(self):
        return [t for t in load_data(TRIPS_FILE) if t["employee_id"] == self.user_id]

    def update_trip(self, trip_id, **changes):
        """Change details of a trip. Allowed: name, destination,
        start_date, end_date, budget, status (Active/Closed)."""
        allowed = {"name", "destination", "start_date", "end_date", "budget", "status"}
        trips = load_data(TRIPS_FILE)
        for trip in trips:
            if trip["trip_id"] == trip_id and trip["employee_id"] == self.user_id:
                for key, value in changes.items():
                    if key not in allowed:
                        raise ValueError(f"You cannot change '{key}'.")
                    trip[key] = value
                check_date(trip["start_date"])
                check_date(trip["end_date"])
                if check_date(trip["end_date"]) < check_date(trip["start_date"]):
                    raise ValueError("End date cannot be before start date.")
                save_data(TRIPS_FILE, trips)
                return trip
        raise ValueError("Trip not found.")

    def close_trip(self, trip_id):
        return self.update_trip(trip_id, status="Closed")

    def _get_active_trip(self, trip_id):
        for t in self.get_my_trips():
            if t["trip_id"] == trip_id:
                if t["status"] != "Active":
                    raise ValueError("This trip is closed. You cannot add claims.")
                return t
        raise ValueError("Trip not found.")

    # ------------------ Submitting claims ------------------
    def _validate_claim(self, category, amount, description):
        if category not in CATEGORIES:
            raise ValueError(f"Category must be one of: {', '.join(CATEGORIES)}")
        if amount <= 0:
            raise ValueError("Amount must be more than 0.")
        if not description.strip():
            raise ValueError("Description cannot be empty.")

    def submit_claim(self, trip_id, category, amount, description, receipt_no=""):
        """Submit one expense claim for a trip. Status starts as Pending."""
        self._get_active_trip(trip_id)
        self._validate_claim(category, amount, description)

        claims = load_data(CLAIMS_FILE)
        claim = {
            "claim_id": make_claim_id(),
            "employee_id": self.user_id,
            "trip_id": trip_id,
            "category": category,
            "amount": amount,
            "description": description.strip(),
            "receipt_no": receipt_no.strip(),
            "date_submitted": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "status": PENDING,
            "rejection_reason": "",
        }
        claims.append(claim)
        save_data(CLAIMS_FILE, claims)
        return claim

    def submit_multiple_claims(self, trip_id, claim_list):
        """Submit many claims at once.
        claim_list = [{"category": "Food", "amount": 500,
                       "description": "Lunch", "receipt_no": "R1"}, ...]
        Returns (submitted_claims, errors)."""
        submitted, errors = [], []
        for i, item in enumerate(claim_list, start=1):
            try:
                claim = self.submit_claim(
                    trip_id,
                    item.get("category", ""),
                    item.get("amount", 0),
                    item.get("description", ""),
                    item.get("receipt_no", ""),
                )
                submitted.append(claim)
            except ValueError as err:
                errors.append(f"Claim {i}: {err}")
        return submitted, errors

    # ------------------ Edit and delete pending claims ------------------
    def _find_my_claim(self, claims, claim_id):
        for c in claims:
            if c["claim_id"] == claim_id and c["employee_id"] == self.user_id:
                return c
        raise ValueError("Claim not found.")

    def edit_claim(self, claim_id, **changes):
        """Edit category, amount, description or receipt_no of a PENDING claim."""
        allowed = {"category", "amount", "description", "receipt_no"}
        claims = load_data(CLAIMS_FILE)
        claim = self._find_my_claim(claims, claim_id)

        if claim["status"] != PENDING:
            raise ValueError("Only pending claims can be edited.")

        for key in changes:
            if key not in allowed:
                raise ValueError(f"You cannot change '{key}'.")

        updated = {**claim, **changes}
        self._validate_claim(updated["category"], updated["amount"], updated["description"])
        claim.update(changes)
        save_data(CLAIMS_FILE, claims)
        return claim

    def delete_claim(self, claim_id):
        """Delete a PENDING claim."""
        claims = load_data(CLAIMS_FILE)
        claim = self._find_my_claim(claims, claim_id)

        if claim["status"] != PENDING:
            raise ValueError("Only pending claims can be deleted.")

        claims.remove(claim)
        save_data(CLAIMS_FILE, claims)
        return True

    # ------------------ Search and status tracking ------------------
    def get_my_claims(self):
        return [c for c in load_data(CLAIMS_FILE) if c["employee_id"] == self.user_id]

    def search_claims(self, keyword="", status="", trip_id="", category=""):
        """Search this employee's claims. Leave a filter empty to skip it."""
        results = self.get_my_claims()
        if keyword:
            k = keyword.lower()
            results = [
                c for c in results
                if k in c["description"].lower()
                or k in c["claim_id"].lower()
                or k in c["receipt_no"].lower()
            ]
        if status:
            results = [c for c in results if c["status"].lower() == status.lower()]
        if trip_id:
            results = [c for c in results if c["trip_id"] == trip_id]
        if category:
            results = [c for c in results if c["category"].lower() == category.lower()]
        return results

    def track_claim_status(self, claim_id):
        """Return the status of one claim (and rejection reason if any)."""
        claim = self._find_my_claim(load_data(CLAIMS_FILE), claim_id)
        info = {"claim_id": claim_id, "status": claim["status"]}
        if claim["status"] == "Rejected":
            info["reason"] = claim["rejection_reason"]
        return info

    def status_summary(self):
        """Count of claims by status, e.g. {'Pending': 2, 'Approved': 1}."""
        summary = {}
        for c in self.get_my_claims():
            summary[c["status"]] = summary.get(c["status"], 0) + 1
        return summary


# ---------------------------------------------------------------
# Simple menu to try the module (run: python employee.py)
# ---------------------------------------------------------------
def show_claims(claims):
    if not claims:
        print("No claims found.")
        return
    for c in claims:
        print(f"{c['claim_id']} | {c['trip_id']} | {c['category']} | "
              f"Rs.{c['amount']} | {c['status']} | {c['description']}")


def employee_menu(emp):
    while True:
        print(f"\n--- Welcome {emp.name} ---")
        print("1. Create trip")
        print("2. View my trips")
        print("3. Submit claim")
        print("4. Edit pending claim")
        print("5. Delete pending claim")
        print("6. Search claims")
        print("7. Track claim status")
        print("8. Logout")
        choice = input("Choose: ").strip()

        try:
            if choice == "1":
                trip = emp.create_trip(
                    input("Trip name: "), input("Destination: "),
                    input("Start date (YYYY-MM-DD): "),
                    input("End date (YYYY-MM-DD): "),
                    float(input("Budget: ")),
                )
                print("Trip created:", trip["trip_id"])
            elif choice == "2":
                for t in emp.get_my_trips():
                    print(t["trip_id"], t["name"], t["status"], "Budget:", t["budget"])
            elif choice == "3":
                print("Categories:", ", ".join(CATEGORIES))
                claim = emp.submit_claim(
                    input("Trip ID: "), input("Category: "),
                    float(input("Amount: ")), input("Description: "),
                    input("Receipt no (optional): "),
                )
                print("Claim submitted:", claim["claim_id"])
            elif choice == "4":
                cid = input("Claim ID: ")
                field = input("Field to change (category/amount/description/receipt_no): ")
                value = input("New value: ")
                if field == "amount":
                    value = float(value)
                emp.edit_claim(cid, **{field: value})
                print("Claim updated.")
            elif choice == "5":
                emp.delete_claim(input("Claim ID: "))
                print("Claim deleted.")
            elif choice == "6":
                show_claims(emp.search_claims(
                    keyword=input("Keyword (or Enter): "),
                    status=input("Status (or Enter): "),
                ))
            elif choice == "7":
                print(emp.track_claim_status(input("Claim ID: ")))
            elif choice == "8":
                break
            else:
                print("Invalid choice.")
        except ValueError as err:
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
                    input("Password: "), input("Department: "),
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