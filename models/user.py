
import re
from datetime import datetime


class User:
    VALID_ROLES = ("employee", "manager", "finance", "admin")

    def __init__(self, user_id, name, email, password, role="employee"):
        self._user_id = str(user_id)
        self._name = name.strip()
        self._email = email.strip().lower()
        self._password = password
        self._role = role.strip().lower()
        self._created_at = datetime.now().isoformat()

        self.validate_user()

    def validate_user(self):
        if not self._user_id:
            raise ValueError("User ID is required.")

        if not self._name:
            raise ValueError("Name is required.")

        if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", self._email):
            raise ValueError("Enter a valid email address.")

        if len(self._password) < 8:
            raise ValueError("Password must contain at least 8 characters.")

        if self._role not in self.VALID_ROLES:
            raise ValueError("Invalid user role.")

    @property
    def user_id(self):
        return self._user_id

    @property
    def name(self):
        return self._name

    @property
    def email(self):
        return self._email

    @property
    def role(self):
        return self._role

    def display_profile(self):
        return {
            "user_id": self._user_id,
            "name": self._name,
            "email": self._email,
            "role": self._role,
            "created_at": self._created_at
        }

    def update_profile(self, name=None, email=None):
        old_name = self._name
        old_email = self._email

        try:
            if name is not None:
                self._name = name.strip()

            if email is not None:
                self._email = email.strip().lower()

            self.validate_user()

        except ValueError:
            self._name = old_name
            self._email = old_email
            raise

    def to_dict(self):
        return {
            "user_id": self._user_id,
            "name": self._name,
            "email": self._email,
            "role": self._role,
            "created_at": self._created_at
        }
