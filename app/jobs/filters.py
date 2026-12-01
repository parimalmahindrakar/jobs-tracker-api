import re
from datetime import datetime
from fastapi import HTTPException

RESERVED = {"page", "size", "fields"}

FIELD_TYPES = {
    "status": "keyword",
    "duration": "number",
    "added_ts": "date",
    "customer_id": "keyword",
    "job_title": "text"
}

SELECTABLE_FIELDS = {
    "job_id",
    "customer_id",
    "job_title",
    "description",
    "module",
    "submodule",
    "added_ts",
    "completion_ts",
    "duration",
    "status",
    "error_description",
}

OPERATOR_PATTERN = re.compile(r"^__(gte|gt|lte|lt|is|not)__(.*)$")

RANGE_OPERATORS = {"gt", "gte", "lt", "lte"}


def bad_request(detail: str) -> HTTPException:
    return HTTPException(status_code=400, detail=detail)


def cast(field: str, raw: str):
    raw = raw.strip()
    if not raw:
        raise bad_request(f"empty field for {field}")
    if len(raw) > 100:
        raise bad_request(f"{field} value is too long")
    if FIELD_TYPES[field] == "number":
        try:
            return float(raw)
        except ValueError:
            raise bad_request(f"{field} must be the number")
    if field == "status":
        return raw.upper()
    if FIELD_TYPES[field] == "date":
        try:
            datetime.fromisoformat(raw)
        except ValueError:
            raise bad_request(f"{field} must be ISO Date or datetime")
    return raw


def parse_filters(params) :
    in_list: dict[str, list] = {}
    not_in_list: dict[str, list] = {}
    range_list: dict[str, dict] = {}
    text_list: dict[str, str] = {}

    for field, raw in params:
        if field in RESERVED:
            continue
        if field not in FIELD_TYPES:
            raise bad_request(f"unknown filter field : {field}")
        kind = FIELD_TYPES[field]
        if kind == "text":
            text_list[field] = cast(field, raw)
            continue
        match_ = OPERATOR_PATTERN.match(raw)
        if match_ is None:
            raise bad_request(f"{field} requires an operator, for example __is__value")
        operator, value = match_.groups()
        if operator in RANGE_OPERATORS:
            if FIELD_TYPES[field] == "keyword":
                raise bad_request(f"operator {operator} is not supported for {field}")
            range_list.setdefault(field, {})[operator] = cast(field, value)
        else:
            target = in_list if operator == "is" else not_in_list
            target.setdefault(field, []).append(cast(field, value))

    return in_list, not_in_list, range_list, text_list


def parse_fields(params) -> list[str] | None:
    fields: list[str] = []

    for key, raw in params:
        if key != "fields":
            continue
        name = raw.strip()
        if name not in SELECTABLE_FIELDS:
            raise bad_request(f"unknown field: {name}")
        if name not in fields:
            fields.append(name)

    return fields or None
