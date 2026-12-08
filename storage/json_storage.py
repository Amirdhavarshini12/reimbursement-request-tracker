
import json
import os
from pathlib import Path


class JSONStorage:

    def __init__(self, file_path):
        self.file_path = Path(file_path)
        self.file_path.parent.mkdir(parents=True, exist_ok=True)

        if not self.file_path.exists():
            self.save_data([])

    def _convert_record(self, record):
        if hasattr(record, "to_dict"):
            return record.to_dict()

        if isinstance(record, dict):
            return record.copy()

        raise TypeError("Record must be a dictionary or model object.")

    def load_data(self):
        try:
            with open(self.file_path, "r", encoding="utf-8") as file:
                data = json.load(file)

            if not isinstance(data, list):
                raise ValueError("Storage file must contain a JSON list.")

            return data

        except json.JSONDecodeError as error:
            raise ValueError("Storage file contains invalid JSON.") from error

    def save_data(self, data):
        if not isinstance(data, list):
            raise TypeError("Data must be a list.")

        temporary_path = self.file_path.with_suffix(
            self.file_path.suffix + ".tmp"
        )

        try:
            with open(temporary_path, "w", encoding="utf-8") as file:
                json.dump(data, file, indent=4)

            os.replace(temporary_path, self.file_path)

        finally:
            if temporary_path.exists():
                temporary_path.unlink()

    def add_record(self, record, id_field="id"):
        record = self._convert_record(record)
        records = self.load_data()

        record_id = record.get(id_field)

        if record_id is None or str(record_id).strip() == "":
            raise ValueError("Record ID is required.")

        if any(str(item.get(id_field)) == str(record_id)
               for item in records):
            raise ValueError("Duplicate record ID.")

        records.append(record)
        self.save_data(records)

        return record

    def get_record_by_id(self, record_id, id_field="id"):
        records = self.load_data()

        for record in records:
            if str(record.get(id_field)) == str(record_id):
                return record

        return None

    def update_record(self, record_id, updated_data, id_field="id"):
        updated_data = self._convert_record(updated_data)
        records = self.load_data()

        for index, record in enumerate(records):
            if str(record.get(id_field)) == str(record_id):
                if str(updated_data.get(id_field)) != str(record_id):
                    raise ValueError("Record ID cannot be changed.")

                records[index] = updated_data
                self.save_data(records)
                return True

        return False

    def delete_record(self, record_id, id_field="id"):
        records = self.load_data()

        updated_records = [
            record for record in records
            if str(record.get(id_field)) != str(record_id)
        ]

        if len(updated_records) == len(records):
            return False

        self.save_data(updated_records)
        return True
