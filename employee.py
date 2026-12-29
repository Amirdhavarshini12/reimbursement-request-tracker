"""
employee.py - Employee and Trip/Project Management module
Author: Akanksha

Uses Amirtha's core code:
    models/user.py            -> User
    models/reimbursement.py   -> Reimbursement
    models/receipt.py         -> Receipt
    storage/json_storage.py   -> JSONStorage
    services/validation.py    -> ValidationService

REQUIRED FEATURES
- Employee class (inherits from User)
- Employee registration and login
- Create and manage trips/projects
- Submit multiple expense claims
- Edit and delete pending claims
- Claim search and status tracking

EXTRA FEATURES
- Update profile and change password
- Trip summary (budget used / remaining)
- Add a receipt to an existing claim, view claim details
- Duplicate claim prevention
- Resubmit a rejected claim
- Advanced search (amount range, date range, sorting)
- Expense summary by status and by category
"""

import hashlib
import os
import sys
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
#   data/approvals.json       -> approval / rejection history (staff.py)
# ---------------------------------------------------------------
employees_db = JSONStorage("data/users.json")
trips_db = JSONStorage("data/trips.json")
claims_db = JSONStorage("data/reimbursements.json")
receipts_db = JSONStorage("data/receipts.json")
approvals_db = JSONStorage("data/approvals.json")   # decisions made by managers/finance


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
    """A trip or project that expenses belong to.
    The data is private (_name, _budget ...) and is read through
    properties, so it cannot be changed by mistake (encapsulation)."""

    VALID_STATUSES = ("Active", "Closed")

    def __init__(self, trip_id, employee_id, name, destination,
                 start_date, end_date, budget, status="Active",
                 purpose="", project_name=""):
        self._trip_id = str(trip_id)
        self._employee_id = str(employee_id)
        self._name = name.strip()
        self._destination = destination.strip()
        self._start_date = str(start_date)
        self._end_date = str(end_date)
        self._budget = float(budget)
        self._status = status
        self._purpose = purpose.strip()
        self._project_name = project_name.strip()
        self.validate_trip()

    # read-only properties
    @property
    def trip_id(self): return self._trip_id
    @property
    def employee_id(self): return self._employee_id
    @property
    def name(self): return self._name
    @property
    def destination(self): return self._destination
    @property
    def start_date(self): return self._start_date
    @property
    def end_date(self): return self._end_date
    @property
    def budget(self): return self._budget
    @property
    def status(self): return self._status
    @property
    def purpose(self): return self._purpose
    @property
    def project_name(self): return self._project_name

    def validate_trip(self):
        if not self._name:
            raise ValueError("Trip name is required.")
        start = check_date(self._start_date)
        end = check_date(self._end_date)
        if end < start:
            raise ValueError("End date cannot be before start date.")
        if self._budget <= 0:
            raise ValueError("Budget must be greater than zero.")
        if self._status not in self.VALID_STATUSES:
            raise ValueError("Trip status must be Active or Closed.")

    def to_dict(self):
        return {
            "trip_id": self._trip_id,
            "employee_id": self._employee_id,
            "name": self._name,
            "destination": self._destination,
            "start_date": self._start_date,
            "end_date": self._end_date,
            "budget": self._budget,
            "status": self._status,
            "purpose": self._purpose,
            "project_name": self._project_name,
        }

    def __str__(self):
        return f"{self._trip_id}: {self._name} ({self._destination})"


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

    def __str__(self):
        return f"Employee {self.user_id}: {self.name} ({self._department or 'no department'})"

    def to_dict(self):
        # Same method name as User.to_dict(), but it also saves the
        # department and password hash (polymorphism / method overriding)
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

    # ------------------ EXTRA: profile and password ------------------
    def _saved_record(self):
        saved = employees_db.get_record_by_id(self.user_id, id_field="user_id")
        if saved is None:
            raise ValueError("Employee not found.")
        return saved

    def update_profile(self, name=None, email=None, department=None):
        """Change name, email or department and save it."""
        saved = self._saved_record()

        if email is not None:
            new_email = email.strip().lower()
            for u in employees_db.load_data():
                if u.get("email") == new_email and u.get("user_id") != self.user_id:
                    raise ValueError("This email is already registered.")

        # User.update_profile checks the values and restores them on error
        super().update_profile(name=name, email=email)
        if department is not None:
            self._department = department.strip()

        saved.update({
            "name": self.name,
            "email": self.email,
            "department": self._department,
        })
        employees_db.update_record(self.user_id, saved, id_field="user_id")
        return {**self.display_profile(), "department": self._department}

    def change_password(self, old_password, new_password):
        """Change the login password."""
        saved = self._saved_record()

        if saved.get("password_hash") != self.hash_password(old_password):
            raise ValueError("Old password is wrong.")
        if len(new_password) < 8:
            raise ValueError("Password must contain at least 8 characters.")
        if new_password == old_password:
            raise ValueError("New password must be different from the old one.")

        new_hash = self.hash_password(new_password)
        saved["password_hash"] = new_hash
        employees_db.update_record(self.user_id, saved, id_field="user_id")
        self._password = new_password
        self._password_hash = new_hash
        return True

    # ------------------ Trip / project management ------------------
    def create_trip(self, name, destination, start_date, end_date, budget,
                    purpose="", project_name=""):
        """Create a new trip/project for this employee.
        purpose      : why the trip is made
        project_name : the project the trip belongs to"""
        trip_id = "TRP-" + uuid.uuid4().hex[:6].upper()
        trip = Trip(trip_id, self.user_id, name, destination,
                    start_date, end_date, budget,
                    purpose=purpose, project_name=project_name)
        trips_db.add_record(trip, id_field="trip_id")
        return trip

    def get_my_trips(self):
        return [
            Trip(**t) for t in trips_db.load_data()
            if t["employee_id"] == self.user_id
        ]

    def update_trip(self, trip_id, **changes):
        """Change a trip. Allowed: name, destination, start_date,
        end_date, budget, purpose, project_name, status (Active/Closed)."""
        allowed = {"name", "destination", "start_date", "end_date",
                   "budget", "purpose", "project_name", "status"}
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

    def _get_trip(self, trip_id):
        for trip in self.get_my_trips():
            if trip.trip_id == trip_id:
                return trip
        raise ValueError("Trip not found.")

    def _get_active_trip(self, trip_id):
        trip = self._get_trip(trip_id)
        if trip.status != "Active":
            raise ValueError("This trip is closed.")
        return trip

    # ------------------ EXTRA: trip summary ------------------
    def trip_summary(self, trip_id):
        """Show how much of the trip budget is used.
        Rejected claims are not counted."""
        trip = self._get_trip(trip_id)
        totals = {"Pending": 0.0, "Approved": 0.0, "Rejected": 0.0}
        count = 0
        for c in self.get_my_claims():
            if c.project_id == trip.trip_id:
                totals[c.status] += c.amount
                count += 1

        claimed = totals["Pending"] + totals["Approved"]
        return {
            "trip_id": trip.trip_id,
            "trip_name": trip.name,
            "status": trip.status,
            "budget": trip.budget,
            "claims": count,
            "pending_amount": totals["Pending"],
            "approved_amount": totals["Approved"],
            "rejected_amount": totals["Rejected"],
            "total_claimed": claimed,
            "remaining_budget": trip.budget - claimed,
            "percent_used": round(claimed / trip.budget * 100, 1),
            "over_budget": claimed > trip.budget,
        }

    # ------------------ Finding claims and receipts ------------------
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

    @staticmethod
    def _history_for(claim_id):
        """Decisions made on a claim by managers / finance (oldest first)."""
        records = [h for h in approvals_db.load_data() if h["claim_id"] == claim_id]
        return sorted(records, key=lambda h: h["date_time"])

    @staticmethod
    def _receipts_for(claim_id):
        return [r for r in receipts_db.load_data() if r["claim_id"] == claim_id]

    @staticmethod
    def _build_receipt(claim, receipt):
        """Make a Receipt object for a claim and check it."""
        receipt_obj = Receipt(
            make_receipt_id(),
            claim.claim_id,
            receipt.get("merchant_name", ""),
            receipt.get("receipt_date", ""),
            claim.amount,
            receipt.get("receipt_number", ""),
            receipt.get("filename"),
        )
        receipt_obj.check_receipt_information(claim.claim_id, claim.amount)
        ValidationService.validate_receipt_claim(
            receipt_obj.to_dict(), claim.to_dict())
        return receipt_obj

    def _check_duplicate(self, claim):
        """EXTRA: stop the same claim being submitted twice.
        Rejected claims are ignored, so they can be submitted again."""
        new = claim.to_dict()
        for c in self.get_my_claims():
            old = c.to_dict()
            if (old["status"] != "Rejected"
                    and old["project_id"] == new["project_id"]
                    and old["category"].lower() == new["category"].lower()
                    and old["amount"] == new["amount"]
                    and old["description"].lower() == new["description"].lower()):
                raise ValueError(
                    f"A similar claim already exists ({old['claim_id']}).")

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
        self._check_duplicate(claim)
        receipt_obj = self._build_receipt(claim, receipt) if receipt else None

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

        # Keep the receipt amount the same as the claim amount
        if "amount" in changes:
            for r in self._receipts_for(claim.claim_id):
                r["amount"] = claim.amount
                receipts_db.update_record(r["receipt_id"], r, id_field="receipt_id")
        return claim

    def delete_claim(self, claim_id):
        """Delete a PENDING claim (and its receipt)."""
        claim = self._find_my_claim(claim_id)
        if claim.status != "Pending":
            raise ValueError("Only pending claims can be deleted.")

        claims_db.delete_record(claim.claim_id, id_field="claim_id")

        for r in self._receipts_for(claim.claim_id):
            receipts_db.delete_record(r["receipt_id"], id_field="receipt_id")
        return True

    # ------------------ EXTRA: receipts and claim details ------------------
    def add_receipt(self, claim_id, receipt):
        """Add a receipt to a PENDING claim that has none yet."""
        claim = self._find_my_claim(claim_id)
        if claim.status != "Pending":
            raise ValueError("Receipts can only be added to pending claims.")
        if self._receipts_for(claim.claim_id):
            raise ValueError("This claim already has a receipt.")

        receipt_obj = self._build_receipt(claim, receipt)
        receipts_db.add_record(receipt_obj, id_field="receipt_id")
        return receipt_obj

    def view_claim_details(self, claim_id):
        """Return the claim, its receipts and the trip it belongs to."""
        claim = self._find_my_claim(claim_id)
        trip = trips_db.get_record_by_id(claim.project_id, id_field="trip_id")
        return {
            "claim": claim.to_dict(),
            "receipts": self._receipts_for(claim.claim_id),
            "trip": trip,
            "history": self._history_for(claim.claim_id),
        }

    # ------------------ EXTRA: resubmit a rejected claim ------------------
    def resubmit_claim(self, claim_id, **changes):
        """Make a new Pending claim from a REJECTED one.
        You can change category, amount, description or project_id."""
        allowed = {"category", "amount", "description", "project_id"}
        for key in changes:
            if key not in allowed:
                raise ValueError(f"You cannot change '{key}'.")

        old = self._find_my_claim(claim_id)
        if old.status != "Rejected":
            raise ValueError("Only rejected claims can be resubmitted.")

        d = {**old.to_dict(), **changes}
        return self.submit_claim(
            d["project_id"], d["category"], d["amount"], d["description"])

    # ------------------ Search and status tracking ------------------
    def get_my_claims(self):
        return [c for c in self._load_claims() if c.employee_id == self.user_id]

    def search_claims(self, keyword="", status="", project_id="", category="",
                      min_amount=None, max_amount=None,
                      date_from="", date_to="", sort_by="", descending=False):
        """Search this employee's claims. Leave a filter empty to skip it.

        date_from / date_to : YYYY-MM-DD (looks at the submission date)
        sort_by             : "date", "amount" or "status"
        """
        if date_from:
            check_date(date_from)
        if date_to:
            check_date(date_to)
        if sort_by and sort_by not in ("date", "amount", "status"):
            raise ValueError("sort_by must be date, amount or status.")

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
            if min_amount is not None and d["amount"] < float(min_amount):
                continue
            if max_amount is not None and d["amount"] > float(max_amount):
                continue
            sub_day = d["submission_date"][:10]
            if date_from and sub_day < date_from:
                continue
            if date_to and sub_day > date_to:
                continue
            results.append(c)

        if sort_by:
            keys = {
                "date": lambda c: c.to_dict()["submission_date"],
                "amount": lambda c: c.amount,
                "status": lambda c: c.status,
            }
            results.sort(key=keys[sort_by], reverse=descending)
        return results

    def track_claim_status(self, claim_id):
        """Return the approval status and payment status of one claim."""
        claim = self._find_my_claim(claim_id)
        result = {
            "claim_id": claim.claim_id,
            "status": claim.status,
            "payment_status": claim.payment_status,
            "rejection_reason": "",
        }
        if claim.status == "Rejected":
            rejections = [h for h in self._history_for(claim.claim_id)
                          if h["action"] == "Rejected"]
            if rejections:
                result["rejection_reason"] = rejections[-1].get("reason", "")
        return result

    def status_summary(self):
        """Count of claims by status, e.g. {'Pending': 2, 'Approved': 1}."""
        summary = {}
        for c in self.get_my_claims():
            summary[c.status] = summary.get(c.status, 0) + 1
        return summary

    # ------------------ EXTRA: expense summary ------------------
    def expense_summary(self):
        """Money totals by status and by category (all this employee's claims).
        Rejected claims are not counted in by_category or grand_total."""
        by_status, by_category = {}, {}
        for c in self.get_my_claims():
            d = c.to_dict()
            by_status[d["status"]] = by_status.get(d["status"], 0) + c.amount
            if d["status"] != "Rejected":
                cat = d["category"].title()
                by_category[cat] = by_category.get(cat, 0) + c.amount
        return {
            "by_status": by_status,
            "by_category": by_category,
            "grand_total": sum(by_category.values()),
        }


# ---------------------------------------------------------------
# Terminal screens (colours, boxes, tables, progress bars)
# Run:  python employee.py   (or choose Employee Portal in main.py)
# ---------------------------------------------------------------
try:
    sys.stdout.reconfigure(encoding="utf-8")   # so boxes and icons show
except (AttributeError, OSError):
    pass

USE_COLOR = (sys.stdout.isatty() or bool(os.environ.get("FORCE_COLOR"))) \
    and not os.environ.get("NO_COLOR")
if USE_COLOR and os.name == "nt":
    os.system("")      # turns on colours in the Windows terminal

WIDTH = 54


def paint(text, code):
    return f"\033[{code}m{text}\033[0m" if USE_COLOR else str(text)


def bold(t): return paint(t, "1")
def dim(t): return paint(t, "2")
def red(t): return paint(t, "31")
def green(t): return paint(t, "32")
def yellow(t): return paint(t, "33")
def cyan(t): return paint(t, "36")
def magenta(t): return paint(t, "35")


def banner(title, subtitle=""):
    """Big box at the top of a screen."""
    line = "═" * WIDTH
    print()
    print(cyan("╔" + line + "╗"))
    print(cyan("║") + bold(title.center(WIDTH)) + cyan("║"))
    if subtitle:
        print(cyan("║") + dim(subtitle.center(WIDTH)) + cyan("║"))
    print(cyan("╚" + line + "╝"))


def section(title):
    print("\n" + cyan("── ") + bold(title) + " " + cyan("─" * max(3, WIDTH - len(title) - 3)))


def menu_line(number, icon, text):
    print(f"  {yellow(str(number).rjust(2))}  {icon}  {text}")


def success(msg): print(green("  ✔ " + msg))
def error(msg): print(red("  ✖ " + msg))
def info(msg): print(cyan("  ℹ " + msg))
def warn(msg): print(yellow("  ⚠ " + msg))


def ask(text):
    return input(dim("  › ") + text)


def kv(label, value):
    print(f"  {dim(str(label).replace('_', ' ').capitalize().ljust(18))} {value}")


def print_dict(data):
    for key, value in data.items():
        kv(key, value)


def money(amount):
    return f"Rs.{float(amount):,.2f}"


def bar(percent, width=24):
    """Progress bar like  ██████░░░░  42%"""
    filled = max(0, min(width, round(percent / 100 * width)))
    color = green if percent < 70 else (yellow if percent <= 100 else red)
    return color("█" * filled) + dim("░" * (width - filled)) + f" {percent}%"


def status_text(status):
    colors = {"Pending": yellow, "Approved": green, "Rejected": red, "Paid": green}
    icons = {"Pending": "⏳", "Approved": "✔", "Rejected": "✖", "Paid": "💰"}
    color = colors.get(status, str)
    return color(f"{icons.get(status, '•')} {status}")


def show_claims(claims):
    """Print claims as a neat table."""
    if not claims:
        info("No claims found.")
        return

    headers = ["Claim ID", "Trip", "Category", "Amount", "Status", "Description"]
    rows = []
    for c in claims:
        d = c.to_dict()
        desc = d["description"]
        desc = desc if len(desc) <= 22 else desc[:21] + "…"
        rows.append([d["claim_id"], d["project_id"], d["category"],
                     money(d["amount"]), d["status"], desc])

    widths = [max(len(h), *(len(r[i]) for r in rows)) for i, h in enumerate(headers)]
    widths[4] += 2     # room for the status icon

    print()
    print("  " + "  ".join(bold(h.ljust(widths[i])) for i, h in enumerate(headers)))
    print("  " + cyan("  ".join("─" * w for w in widths)))
    for r in rows:
        cells = []
        for i, cell in enumerate(r):
            if i == 4:
                pad = " " * (widths[i] - len(cell) - 2)
                cells.append(status_text(cell) + pad)
            else:
                cells.append(cell.ljust(widths[i]))
        print("  " + "  ".join(cells))
    print(dim(f"\n  {len(rows)} claim(s)"))


def show_trip_summary(s):
    section(f"Trip summary: {s['trip_name']}")
    kv("Trip ID", s["trip_id"])
    kv("Status", green("Active") if s["status"] == "Active" else dim("Closed"))
    kv("Budget", money(s["budget"]))
    kv("Claimed", money(s["total_claimed"]))
    kv("Remaining", money(s["remaining_budget"]))
    kv("Budget used", bar(s["percent_used"]))
    print()
    kv("⏳ Pending", money(s["pending_amount"]))
    kv("✔ Approved", money(s["approved_amount"]))
    kv("✖ Rejected", money(s["rejected_amount"]) + dim("  (not counted)"))
    kv("Number of claims", s["claims"])
    if s["over_budget"]:
        warn("You are OVER the budget for this trip!")


def show_expense_summary(s):
    section("Expense summary")
    if not s["by_status"]:
        info("No claims yet.")
        return
    print(bold("  By status"))
    for status, total in s["by_status"].items():
        kv(status_text(status), money(total))
    print(bold("\n  By category") + dim("  (rejected not counted)"))
    grand = s["grand_total"] or 1
    for cat, total in sorted(s["by_category"].items(), key=lambda x: -x[1]):
        kv(cat, bar(round(total / grand * 100), 16) + "  " + money(total))
    print()
    kv("Grand total", bold(money(s["grand_total"])))


def ask_number(text):
    """Ask for a number. Blank means 'skip' (returns None)."""
    value = ask(text).strip()
    return float(value) if value else None


def ask_receipt():
    if ask("Add receipt details? (y/n): ").strip().lower() != "y":
        return None
    return ask_receipt_details()


def ask_receipt_details():
    return {
        "merchant_name": ask("Merchant name: "),
        "receipt_date": ask("Receipt date (YYYY-MM-DD): "),
        "receipt_number": ask("Receipt number: "),
    }


def run_menu(title, options, emp):
    """Show a small menu and run the chosen action. 0 = go back.
    options = [(icon, label, function), ...] - each function takes emp."""
    while True:
        section(title)
        for number, (icon, label, _) in enumerate(options, start=1):
            menu_line(number, icon, label)
        menu_line(0, "↩ ", dim("Back"))
        choice = ask("Choose: ").strip()

        if choice == "0":
            return
        if not choice.isdigit() or not 1 <= int(choice) <= len(options):
            error("Invalid choice.")
            continue
        try:
            options[int(choice) - 1][2](emp)
        except (ValueError, TypeError) as err:
            error(str(err))


# ---------- actions used by the menus ----------
def do_create_trip(emp):
    trip = emp.create_trip(
        ask("Trip name: "), ask("Destination: "),
        ask("Start date (YYYY-MM-DD): "),
        ask("End date (YYYY-MM-DD): "),
        float(ask("Budget: ")),
        purpose=ask("Purpose of the trip: "),
        project_name=ask("Project (press Enter to skip): "),
    )
    success(f"Trip created. Trip ID: {bold(trip.trip_id)}")


def do_view_trips(emp):
    trips = emp.get_my_trips()
    if not trips:
        info("No trips yet.")
        return
    print()
    for t in trips:
        tag = green("● Active") if t.status == "Active" else dim("○ Closed")
        print(f"  {bold(t.trip_id)}  {t.name} ({t.destination})  {tag}")
        print(dim(f"      {t.start_date} to {t.end_date}   Budget: {money(t.budget)}"))
        if t.purpose or t.project_name:
            print(dim(f"      Purpose: {t.purpose or '-'}   Project: {t.project_name or '-'}"))


def do_trip_summary(emp):
    show_trip_summary(emp.trip_summary(ask("Trip ID: ")))


def do_update_trip(emp):
    tid = ask("Trip ID: ")
    field = ask("Field (name/destination/start_date/end_date/budget/purpose/project_name): ")
    value = ask("New value: ")
    if field == "budget":
        value = float(value)
    emp.update_trip(tid, **{field: value})
    success("Trip updated.")


def do_close_trip(emp):
    emp.close_trip(ask("Trip ID: "))
    success("Trip closed.")


def do_submit_claim(emp):
    section("Submit claim")
    menu_line(1, "📝", "One claim")
    menu_line(2, "📚", "Many claims for one trip")
    if ask("Choose: ").strip() == "2":
        trip_id = ask("Trip ID: ")
        count = int(ask("How many claims? "))
        items = []
        for i in range(1, count + 1):
            print(bold(f"\n  Claim {i}"))
            items.append({
                "category": ask("  Category: "),
                "amount": float(ask("  Amount: ")),
                "description": ask("  Description: "),
            })
        done, errors = emp.submit_multiple_claims(trip_id, items)
        print()
        if done:
            success(f"{len(done)} claim(s) submitted.")
            for c in done:
                print(dim(f"      {c.claim_id}"))
        for e in errors:
            error(e)
        return

    claim = emp.submit_claim(
        ask("Trip ID: "), ask("Category: "),
        float(ask("Amount: ")), ask("Description: "),
        ask_receipt(),
    )
    success(f"Claim submitted. Claim ID: {bold(claim.claim_id)}")


def do_edit_claim(emp):
    cid = ask("Claim ID: ")
    field = ask("Field (category/amount/description/project_id): ")
    value = ask("New value: ")
    if field == "amount":
        value = float(value)
    emp.edit_claim(cid, **{field: value})
    success("Claim updated.")


def do_delete_claim(emp):
    emp.delete_claim(ask("Claim ID: "))
    success("Claim deleted.")


def do_add_receipt(emp):
    emp.add_receipt(ask("Claim ID: "), ask_receipt_details())
    success("Receipt added.")


def do_claim_details(emp):
    details = emp.view_claim_details(ask("Claim ID: "))
    section("Claim details")
    claim = details["claim"]
    for key, value in claim.items():
        if key in ("status", "payment_status"):
            value = status_text(value)
        elif key == "amount":
            value = money(value)
        kv(key, value)
    trip = details.get("trip")
    if trip:
        print(bold("\n  Trip / project"))
        kv("Trip", f"{trip['name']} ({trip['trip_id']})")
        kv("Where", trip["destination"])
        kv("When", f"{trip['start_date']} to {trip['end_date']}")
        kv("Purpose", trip.get("purpose") or "-")
        kv("Project", trip.get("project_name") or "-")
    print(bold("\n  Receipt"))
    if not details["receipts"]:
        info("No receipt attached.")
    for r in details["receipts"]:
        kv("Merchant", r["merchant_name"])
        kv("Receipt number", r["receipt_number"])
        kv("Date", r["receipt_date"])
    if details.get("history"):
        print(bold("\n  Decisions"))
        for h in details["history"]:
            who = f"{h['staff_name']} on {h['date_time'][:10]}"
            kv(h["action"], who + (f" - {h['reason']}" if h.get("reason") else ""))


def do_search(emp):
    info("Press Enter to skip any filter.")
    show_claims(emp.search_claims(
        keyword=ask("Keyword: "),
        status=ask("Status (Pending/Approved/Rejected): "),
        min_amount=ask_number("Minimum amount: "),
        max_amount=ask_number("Maximum amount: "),
        date_from=ask("From date (YYYY-MM-DD): ").strip(),
        date_to=ask("To date (YYYY-MM-DD): ").strip(),
        sort_by=ask("Sort by (date/amount/status): ").strip(),
    ))


def do_track_status(emp):
    result = emp.track_claim_status(ask("Claim ID: "))
    section("Claim status")
    kv("Claim ID", result["claim_id"])
    kv("Approval", status_text(result["status"]))
    kv("Payment", status_text(result["payment_status"])
       if result["payment_status"] != "Not Applicable"
       else dim("Not applicable"))
    if result.get("rejection_reason"):
        kv("Reason", red(result["rejection_reason"]))


def do_resubmit(emp):
    new = emp.resubmit_claim(ask("Rejected claim ID: "))
    success(f"New claim submitted. Claim ID: {bold(new.claim_id)}")


def do_expense_summary(emp):
    show_expense_summary(emp.expense_summary())


def do_update_profile(emp):
    info("Press Enter to keep the old value.")
    profile = emp.update_profile(
        name=ask("Name: ") or None,
        email=ask("Email: ") or None,
        department=ask("Department: ") or None,
    )
    success("Profile updated.")
    for key in ("user_id", "name", "email", "department"):
        kv(key, profile[key])


def do_change_password(emp):
    emp.change_password(ask("Old password: "),
                        ask("New password (8+ characters): "))
    success("Password changed.")


# ---------- the main employee menu (9 options) ----------
def dashboard(emp):
    """Small box with the employee's numbers."""
    counts = emp.status_summary()
    trips = len(emp.get_my_trips())
    print()
    print("  " + yellow(f"⏳ Pending {counts.get('Pending', 0)}") + "    "
          + green(f"✔ Approved {counts.get('Approved', 0)}") + "    "
          + red(f"✖ Rejected {counts.get('Rejected', 0)}") + "    "
          + cyan(f"🧳 Trips {trips}"))


def employee_menu(emp):
    while True:
        banner(f"Welcome, {emp.name}!",
               f"{emp.department or 'Employee'}  •  ID {emp.user_id}")
        dashboard(emp)
        section("Main menu")
        menu_line(1, "🧳", "Trips / projects")
        menu_line(2, "📝", "Submit claim")
        menu_line(3, "✏️ ", "Edit or delete a pending claim")
        menu_line(4, "🧾", "Receipts and claim details")
        menu_line(5, "🔍", "Search / filter claims")
        menu_line(6, "📍", "Track status / resubmit rejected claim")
        menu_line(7, "📊", "Expense summary")
        menu_line(8, "👤", "My account")
        menu_line(9, "🚪", "Logout")
        choice = ask("Choose: ").strip()

        try:
            if choice == "1":
                run_menu("Trips / projects", [
                    ("➕", "Create trip/project", do_create_trip),
                    ("📋", "View my trips", do_view_trips),
                    ("📈", "Trip summary (budget used)", do_trip_summary),
                    ("🛠️ ", "Update trip", do_update_trip),
                    ("🔒", "Close trip", do_close_trip),
                ], emp)
            elif choice == "2":
                do_submit_claim(emp)
            elif choice == "3":
                run_menu("Edit or delete", [
                    ("✏️ ", "Edit pending claim", do_edit_claim),
                    ("🗑️ ", "Delete pending claim", do_delete_claim),
                ], emp)
            elif choice == "4":
                run_menu("Receipts and details", [
                    ("🧾", "Add receipt to a claim", do_add_receipt),
                    ("📄", "View claim details", do_claim_details),
                ], emp)
            elif choice == "5":
                do_search(emp)
            elif choice == "6":
                run_menu("Status", [
                    ("📍", "Track claim status", do_track_status),
                    ("🔁", "Resubmit a rejected claim", do_resubmit),
                ], emp)
            elif choice == "7":
                do_expense_summary(emp)
            elif choice == "8":
                run_menu("My account", [
                    ("👤", "Update my profile", do_update_profile),
                    ("🔑", "Change password", do_change_password),
                ], emp)
            elif choice == "9":
                info("Logged out. See you soon!")
                break
            else:
                error("Invalid choice.")
        except (ValueError, TypeError) as err:
            error(str(err))


def main():
    while True:
        banner("SMARTREIMBURSE AI", "Employee Portal")
        section("Welcome")
        menu_line(1, "🆕", "Register")
        menu_line(2, "🔐", "Login")
        menu_line(3, "↩ ", "Back")
        choice = ask("Choose: ").strip()
        try:
            if choice == "1":
                emp = Employee.register(
                    ask("Name: "), ask("Email: "),
                    ask("Password (8+ characters): "), ask("Department: "),
                )
                success(f"Registered! Your Employee ID is {bold(emp.user_id)}")
            elif choice == "2":
                emp = Employee.login(ask("Email: "), ask("Password: "))
                employee_menu(emp)
            elif choice == "3":
                break
            else:
                error("Invalid choice.")
        except ValueError as err:
            error(str(err))


if __name__ == "__main__":
    main()