"""
staff.py - Manager / Finance portal
Staff members log in and can:
- see pending claims
- approve or reject a claim (a reason is needed for rejection)
- see the approval history
- get a warning when a receipt number was used on another claim
- record payments (finance only)

Uses the shared core code:
    models/user.py, models/reimbursement.py
    storage/json_storage.py, services/validation.py
Uses the same screen style as employee.py.
"""

import hashlib
import uuid
from datetime import datetime

from models.user import User
from models.reimbursement import Reimbursement
from storage.json_storage import JSONStorage
from services.validation import ValidationService
from employee import (
    banner, section, menu_line, success, error, info, warn, ask, kv,
    money, status_text, show_claims, bold, dim, green, red, yellow,
)

# ---------------------------------------------------------------
# Shared data files (the same ones main.py and employee.py use)
# ---------------------------------------------------------------
users_db = JSONStorage("data/users.json")
claims_db = JSONStorage("data/reimbursements.json")
receipts_db = JSONStorage("data/receipts.json")
trips_db = JSONStorage("data/trips.json")
approvals_db = JSONStorage("data/approvals.json")   # decision history

STAFF_ROLES = ("manager", "finance")
APPROVER_ROLES = ("manager", "finance")   # who can approve / reject
PAYER_ROLES = ("finance",)                # who can record payments


def make_approval_id():
    existing = {a["approval_id"] for a in approvals_db.load_data()}
    while True:
        new_id = "APR-" + uuid.uuid4().hex[:8].upper()
        if new_id not in existing:
            return new_id


# ---------------------------------------------------------------
# StaffMember class (a User with the role manager or finance)
# ---------------------------------------------------------------
class StaffMember(User):
    def __init__(self, user_id, name, email, password, role,
                 department="", password_hash=None):
        super().__init__(user_id, name, email, password, role)
        if self.role not in STAFF_ROLES:
            raise ValueError("Staff role must be manager or finance.")
        self._department = department.strip()
        self._password_hash = password_hash or self.hash_password(password)

    @property
    def department(self):
        return self._department

    @staticmethod
    def hash_password(password):
        return hashlib.sha256(password.encode()).hexdigest()

    def __str__(self):
        return f"{self.role.title()} {self.user_id}: {self.name}"

    def to_dict(self):
        data = super().to_dict()
        data["department"] = self._department
        data["password_hash"] = self._password_hash
        return data

    @classmethod
    def from_dict(cls, data):
        staff = cls(
            data["user_id"], data["name"], data["email"],
            data["password_hash"], data["role"],
            data.get("department", ""),
            password_hash=data["password_hash"],
        )
        staff._created_at = data.get("created_at", staff._created_at)
        return staff

    # ------------------ Registration and login ------------------
    @classmethod
    def register(cls, name, email, password, role, department=""):
        email_clean = email.strip().lower()
        if any(u.get("email") == email_clean for u in users_db.load_data()):
            raise ValueError("This email is already registered.")

        role = role.strip().lower()
        prefix = "MGR-" if role == "manager" else "FIN-"
        user_id = prefix + uuid.uuid4().hex[:6].upper()
        staff = cls(user_id, name, email, password, role, department)

        users_db.add_record(staff, id_field="user_id")
        return staff

    @classmethod
    def login(cls, email, password):
        email = email.strip().lower()
        hashed = cls.hash_password(password)
        for u in users_db.load_data():
            if (u.get("role") in STAFF_ROLES and u.get("email") == email
                    and u.get("password_hash") == hashed):
                return cls.from_dict(u)
        raise ValueError("Wrong email or password (or not a staff account).")

    # ------------------ Permissions ------------------
    def can_approve(self):
        return self.role in APPROVER_ROLES

    def can_pay(self):
        return self.role in PAYER_ROLES

    # ------------------ Looking at claims ------------------
    @staticmethod
    def _load_claims():
        claims = []
        for item in claims_db.load_data():
            try:
                claims.append(Reimbursement(**item))
            except (ValueError, TypeError):
                continue        # skip records that are not valid claims
        return claims

    def _find_claim(self, claim_id):
        claim_id = str(claim_id).strip()
        ValidationService.validate_claim_exists(claim_id, claims_db.load_data())
        return Reimbursement(**claims_db.get_record_by_id(claim_id, "claim_id"))

    def pending_claims(self):
        return [c for c in self._load_claims() if c.status == "Pending"]

    def all_claims(self, status=""):
        claims = self._load_claims()
        if status:
            claims = [c for c in claims if c.status.lower() == status.lower()]
        return claims

    def pending_payments(self):
        return [c for c in self._load_claims()
                if c.status == "Approved" and c.payment_status == "Pending"]

    @staticmethod
    def employee_name(employee_id):
        user = users_db.get_record_by_id(employee_id, "user_id")
        return user["name"] if user else "Unknown"

    def claim_context(self, claim_id):
        """Everything a reviewer needs to see about one claim."""
        claim = self._find_claim(claim_id)
        d = claim.to_dict()
        return {
            "claim": d,
            "employee": self.employee_name(d["employee_id"]),
            "trip": trips_db.get_record_by_id(d["project_id"], "trip_id"),
            "receipts": [r for r in receipts_db.load_data()
                         if r["claim_id"] == claim.claim_id],
            "warnings": self.duplicate_receipt_warnings(claim.claim_id),
            "history": self.approval_history(claim.claim_id),
        }

    def duplicate_receipt_warnings(self, claim_id):
        """Warn if a receipt number was already used on another claim."""
        warnings = []
        all_receipts = receipts_db.load_data()
        mine = [r for r in all_receipts if r["claim_id"] == claim_id]
        for r in mine:
            number = str(r["receipt_number"]).strip().casefold()
            for other in all_receipts:
                if (other["claim_id"] != claim_id
                        and str(other["receipt_number"]).strip().casefold() == number):
                    warnings.append(
                        f"Receipt number {r['receipt_number']} was already "
                        f"used on claim {other['claim_id']}.")
        return warnings

    # ------------------ Approve / reject ------------------
    def _record(self, claim_id, action, reason=""):
        approvals_db.add_record({
            "approval_id": make_approval_id(),
            "claim_id": claim_id,
            "staff_id": self.user_id,
            "staff_name": self.name,
            "role": self.role,
            "action": action,
            "reason": reason.strip(),
            "date_time": datetime.now().isoformat(timespec="seconds"),
        }, id_field="approval_id")

    def review_claim(self, claim_id, decision, reason=""):
        """Approve or reject a pending claim.
        decision = "Approved" or "Rejected" (a reason is needed to reject)."""
        if not self.can_approve():
            raise ValueError("You are not allowed to approve or reject claims.")
        if decision not in ("Approved", "Rejected"):
            raise ValueError("Decision must be Approved or Rejected.")
        if decision == "Rejected" and not reason.strip():
            raise ValueError("A reason is required to reject a claim.")

        claim = self._find_claim(claim_id)
        if claim.employee_id == self.user_id:
            raise ValueError("You cannot review your own claim.")

        claim.change_status(decision)     # core class: only Pending claims
        claims_db.update_record(claim.claim_id, claim, id_field="claim_id")
        self._record(claim.claim_id, decision, reason if decision == "Rejected" else "")
        return claim

    # ------------------ Payments (finance only) ------------------
    def record_payment(self, claim_id):
        if not self.can_pay():
            raise ValueError("Only the finance team can record payments.")

        claim = self._find_claim(claim_id)
        claim.record_payment()            # core class: only Approved, not Paid
        claims_db.update_record(claim.claim_id, claim, id_field="claim_id")
        self._record(claim.claim_id, "Paid")
        return claim

    # ------------------ History ------------------
    @staticmethod
    def approval_history(claim_id=None):
        records = approvals_db.load_data()
        if claim_id:
            records = [r for r in records if r["claim_id"] == str(claim_id).strip()]
        return sorted(records, key=lambda r: r["date_time"])

    def counts(self):
        """Numbers for the small dashboard."""
        claims = self._load_claims()
        return {
            "pending": sum(1 for c in claims if c.status == "Pending"),
            "to_pay": sum(1 for c in claims
                          if c.status == "Approved" and c.payment_status == "Pending"),
            "approved": sum(1 for c in claims if c.status == "Approved"),
            "rejected": sum(1 for c in claims if c.status == "Rejected"),
        }


# ---------------------------------------------------------------
# Screens
# ---------------------------------------------------------------
def action_text(action):
    colors = {"Approved": green, "Rejected": red, "Paid": green}
    icons = {"Approved": "✔", "Rejected": "✖", "Paid": "💰"}
    return colors.get(action, str)(f"{icons.get(action, '•')} {action}")


def show_history(records):
    if not records:
        info("No decisions recorded yet.")
        return
    for r in records:
        print(f"\n  {bold(r['claim_id'])}  {action_text(r['action'])}")
        kv("By", f"{r['staff_name']} ({r['role']})")
        kv("When", r["date_time"].replace("T", " "))
        if r.get("reason"):
            kv("Reason", r["reason"])
    print(dim(f"\n  {len(records)} record(s)"))


def show_claim_context(ctx):
    d = ctx["claim"]
    section(f"Claim {d['claim_id']}")
    kv("Employee", f"{ctx['employee']} ({d['employee_id']})")
    kv("Category", d["category"])
    kv("Amount", money(d["amount"]))
    kv("Description", d["description"])
    kv("Submitted", d["submission_date"][:10])
    kv("Status", status_text(d["status"]))
    if d["payment_status"] != "Not Applicable":
        kv("Payment", status_text(d["payment_status"]))

    trip = ctx["trip"]
    if trip:
        print(bold("\n  Trip / project"))
        kv("Trip", f"{trip['name']} ({trip['trip_id']})")
        kv("Where", trip["destination"])
        kv("When", f"{trip['start_date']} to {trip['end_date']}")
        kv("Purpose", trip.get("purpose") or "-")
        kv("Project", trip.get("project_name") or "-")

    print(bold("\n  Receipt"))
    if not ctx["receipts"]:
        warn("No receipt attached to this claim.")
    for r in ctx["receipts"]:
        kv("Merchant", r["merchant_name"])
        kv("Receipt number", r["receipt_number"])
        kv("Date", r["receipt_date"])
    for w in ctx["warnings"]:
        warn("Possible duplicate: " + w)


def do_pending(staff):
    section("Pending claims")
    show_claims(staff.pending_claims())


def do_review(staff):
    ctx = staff.claim_context(ask("Claim ID: "))
    show_claim_context(ctx)

    if ctx["claim"]["status"] != "Pending":
        warn("This claim was already reviewed.")
        show_history(ctx["history"])
        return

    section("Decision")
    menu_line(1, "✔", "Approve")
    menu_line(2, "✖", "Reject")
    menu_line(0, "↩ ", dim("Cancel"))
    choice = ask("Choose: ").strip()

    claim_id = ctx["claim"]["claim_id"]
    if choice == "1":
        staff.review_claim(claim_id, "Approved")
        success("Claim approved. It is now waiting for payment.")
    elif choice == "2":
        reason = ask("Reason for rejection: ")
        staff.review_claim(claim_id, "Rejected", reason)
        success("Claim rejected. The employee can see the reason.")
    elif choice == "0":
        info("Cancelled.")
    else:
        error("Invalid choice.")


def do_all_claims(staff):
    status = ask("Status (Pending/Approved/Rejected, Enter for all): ").strip()
    section("Claims")
    show_claims(staff.all_claims(status))


def do_history(staff):
    claim_id = ask("Claim ID (Enter for all): ").strip()
    section("Approval history")
    show_history(staff.approval_history(claim_id or None))


def do_payment(staff):
    if not staff.can_pay():
        raise ValueError("Only the finance team can record payments.")
    section("Claims waiting for payment")
    waiting = staff.pending_payments()
    show_claims(waiting)
    if not waiting:
        return

    claim_id = ask("Claim ID to pay (Enter to cancel): ").strip()
    if not claim_id:
        info("Cancelled.")
        return
    if ask("Confirm payment? (yes/no): ").strip().lower() != "yes":
        info("Payment not recorded.")
        return
    staff.record_payment(claim_id)
    success("Payment recorded. Status is now Paid.")


def dashboard(staff):
    c = staff.counts()
    section("Today")
    print(f"  {yellow('⏳ ' + str(c['pending']))} pending   "
          f"{green('✔ ' + str(c['approved']))} approved   "
          f"{red('✖ ' + str(c['rejected']))} rejected   "
          f"{bold('💰 ' + str(c['to_pay']))} to pay")


def staff_menu(staff):
    while True:
        banner(f"Welcome, {staff.name}!",
               f"{staff.role.title()}  •  ID {staff.user_id}")
        dashboard(staff)
        section("Main menu")
        menu_line(1, "📋", "Pending claims")
        menu_line(2, "⚖️ ", "Review a claim (approve / reject)")
        menu_line(3, "🔍", "View all claims")
        menu_line(4, "🕘", "Approval history")
        menu_line(5, "💰", "Record payment (finance)")
        menu_line(6, "🚪", "Logout")
        choice = ask("Choose: ").strip()

        actions = {"1": do_pending, "2": do_review, "3": do_all_claims,
                   "4": do_history, "5": do_payment}
        try:
            if choice in actions:
                actions[choice](staff)
            elif choice == "6":
                info("Logged out. See you soon!")
                break
            else:
                error("Invalid choice.")
        except (ValueError, TypeError) as err:
            error(str(err))


def main():
    while True:
        banner("SMARTREIMBURSE AI", "Manager / Finance Portal")
        section("Welcome")
        menu_line(1, "🆕", "Register staff account")
        menu_line(2, "🔐", "Login")
        menu_line(3, "↩ ", "Back")
        choice = ask("Choose: ").strip()
        try:
            if choice == "1":
                print("  1. Manager   2. Finance")
                role = {"1": "manager", "2": "finance"}.get(ask("Role: ").strip())
                if role is None:
                    raise ValueError("Please choose 1 or 2.")
                staff = StaffMember.register(
                    ask("Name: "), ask("Email: "),
                    ask("Password (8+ characters): "),
                    role, ask("Department: "),
                )
                success(f"Registered! Your ID is {bold(staff.user_id)}")
            elif choice == "2":
                staff = StaffMember.login(ask("Email: "), ask("Password: "))
                success(f"Welcome, {staff.name}!")
                staff_menu(staff)
            elif choice == "3":
                break
            else:
                error("Invalid choice.")
        except ValueError as err:
            error(str(err))


if __name__ == "__main__":
    main()