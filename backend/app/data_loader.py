import csv
import json
from pathlib import Path
from typing import Protocol

from app.harant import enrich_moscow_lawyers, load_harant_property_advocates
from app.moscow_bar import load_moscow_lawyers
from app.moscow_oblast import load_oblast_lawyers
from app.schemas import Lawyer


DATA_DIR = Path(__file__).resolve().parent.parent / "data"
JSON_PATH = DATA_DIR / "lawyers.json"
CSV_PATH = DATA_DIR / "lawyers.csv"

KNOWN_FIELDS = {
    "id",
    "fullName",
    "phone",
    "email",
    "sourceUrl",
    "sourcePlatform",
    "casePrice",
    "consultationPrice",
    "specialization",
    "achievements",
    "rating",
    "reviewsCount",
    "city",
    "region",
    "remoteAvailable",
    "notes",
    "experienceYears",
    "courtCases",
}

LIST_FIELDS = {"specialization"}
BOOL_FIELDS = {"remoteAvailable"}
NUMBER_FIELDS = {
    "casePrice",
    "consultationPrice",
    "rating",
    "reviewsCount",
    "experienceYears",
    "courtCases",
}


class LawyerSource(Protocol):
    def fetch(self) -> list[dict[str, object]]:
        ...


def _to_bool(value: object) -> bool:
    if isinstance(value, bool):
        return value
    return str(value).strip().lower() in {"1", "true", "yes", "да", "y"}


def _to_number(value: object) -> float | int | None:
    if value is None or value == "":
        return None
    if isinstance(value, bool):
        return int(value)
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        return value
    text = str(value).strip().replace(",", ".")
    if "." in text:
        return float(text)
    return int(text)


def _to_list(value: object) -> list[str]:
    if isinstance(value, list):
        return [str(item).strip() for item in value if str(item).strip()]
    if value is None or value == "":
        return []
    return [part.strip() for part in str(value).replace("|", ";").split(";") if part.strip()]


def normalize_record(raw: dict[str, object]) -> dict[str, object]:
    record: dict[str, object] = {}
    extra: dict[str, object] = {}
    for key, value in raw.items():
        if key in LIST_FIELDS:
            record[key] = _to_list(value)
        elif key in BOOL_FIELDS:
            record[key] = None if value is None or value == "" else _to_bool(value)
        elif key in NUMBER_FIELDS:
            record[key] = _to_number(value)
        elif key in KNOWN_FIELDS:
            record[key] = "" if value is None else value
        else:
            extra[key] = value
    record.update(extra)
    return record


class JsonFileSource:
    def __init__(self, path: Path) -> None:
        self.path = path

    def fetch(self) -> list[dict[str, object]]:
        if not self.path.exists():
            return []
        payload = json.loads(self.path.read_text(encoding="utf-8"))
        if isinstance(payload, dict):
            items = payload.get("items", [])
        else:
            items = payload
        return [normalize_record(item) for item in items]


class CsvFileSource:
    def __init__(self, path: Path) -> None:
        self.path = path

    def fetch(self) -> list[dict[str, object]]:
        if not self.path.exists():
            return []
        with self.path.open(encoding="utf-8-sig", newline="") as handle:
            reader = csv.DictReader(handle)
            return [normalize_record(dict(row)) for row in reader]


def _merge_records(groups: list[list[dict[str, object]]]) -> list[dict[str, object]]:
    merged: list[dict[str, object]] = []
    seen: set[str] = set()
    for group in groups:
        for item in group:
            key = str(item.get("registryNumber") or item.get("id") or "")
            if not key or key in seen:
                continue
            seen.add(key)
            merged.append(item)
    return merged


def load_lawyers(search: str | None = None) -> list[Lawyer]:
    query = (search or "").strip()
    if query:
        catalog = [
            item
            for item in load_harant_property_advocates()
            if query.casefold() in str(item.get("fullName") or "").casefold()
            or query.casefold() in str(item.get("registryNumber") or "").casefold()
        ]
        moscow = [] if query.startswith("50/") else enrich_moscow_lawyers(load_moscow_lawyers(query))
        oblast = [] if query.startswith("77/") else enrich_moscow_lawyers(load_oblast_lawyers(query))
        source = _merge_records([catalog, moscow, oblast])
    else:
        source = load_harant_property_advocates() or load_moscow_lawyers()
    records = [normalize_record(item) for item in source]
    return [Lawyer.model_validate(record) for record in records]
