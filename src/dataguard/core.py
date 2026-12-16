"""Data quality rules with bounded, value-free diagnostics."""
from __future__ import annotations

import csv
import math
import re
from contextlib import contextmanager
from collections import Counter
from datetime import date
from pathlib import Path

import yaml

TYPES = {"string", "integer", "number", "boolean", "date"}


@contextmanager
def open_csv(path):
    with Path(path).open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        names = reader.fieldnames
        if not names or len(names) != len(set(names)) or any(not x.strip() for x in names):
            raise ValueError("CSV must have nonempty, unique headers")

        def records():
            for number, row in enumerate(reader, 2):
                if None in row or any(v is None for v in row.values()):
                    raise ValueError(f"Malformed CSV row at record {number}")
                yield number, {k: v.strip() for k, v in row.items()}
        yield names, records()


def read_csv(path):
    with open_csv(path) as (names, records):
        return names, [row for _, row in records]


def parse_value(value, kind):
    if kind == "string":
        return value
    if kind == "integer":
        return int(value)
    if kind == "number":
        number = float(value)
        if not math.isfinite(number):
            raise ValueError("Non-finite number")
        return number
    if kind == "boolean":
        values = {"true": True, "false": False, "1": True, "0": False}
        return values[value.casefold()]
    if kind == "date":
        return date.fromisoformat(value)
    raise ValueError(f"Unsupported type: {kind}")


def load_contract(path):
    try:
        document = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        raise ValueError(f"Invalid contract YAML: {exc}") from exc
    return check_contract(document)


def check_contract(contract):
    if not isinstance(contract, dict) or not isinstance(contract.get("columns"), dict) or not contract["columns"]:
        raise ValueError("Contract requires a nonempty columns mapping")
    if not isinstance(contract.get("allow_extra", True), bool):
        raise ValueError("allow_extra must be boolean")
    for limit in ("min_rows", "max_rows"):
        if limit in contract and (not isinstance(contract[limit], int) or contract[limit] < 0):
            raise ValueError(f"{limit} must be a non-negative integer")
    if contract.get("min_rows", 0) > contract.get("max_rows", float("inf")):
        raise ValueError("min_rows must not exceed max_rows")
    for key, rule in contract["columns"].items():
        if not isinstance(key, str) or not isinstance(rule, dict):
            raise ValueError("Column names must be strings and rules must be mappings")
        if rule.get("type", "string") not in TYPES:
            raise ValueError(f"Unknown type for column {key}")
        for name in ("required", "nullable", "unique"):
            if name in rule and not isinstance(rule[name], bool):
                raise ValueError(f"{key}.{name} must be boolean")
        if "max_null_fraction" in rule and (not isinstance(rule["max_null_fraction"], (int, float))
                or not 0 <= rule["max_null_fraction"] <= 1):
            raise ValueError(f"{key}.max_null_fraction must be between 0 and 1")
        for limit in ("min", "max"):
            if limit in rule and (rule.get("type") not in {"integer", "number"} or
                                 not isinstance(rule[limit], (int, float)) or not math.isfinite(rule[limit])):
                raise ValueError(f"{key}.{limit} requires a numeric column and finite number")
        if "min" in rule and "max" in rule and rule["min"] > rule["max"]:
            raise ValueError(f"{key}.min must not exceed max")
        if "pattern" in rule:
            if rule.get("type", "string") != "string" or not isinstance(rule["pattern"], str):
                raise ValueError(f"{key}.pattern requires a string regex and string type")
            try:
                re.compile(rule["pattern"])
            except re.error as exc:
                raise ValueError(f"{key}.pattern is invalid: {exc}") from exc
        if "allowed" in rule and not isinstance(rule["allowed"], list):
            raise ValueError(f"{key}.allowed must be a list")
    return contract


def validate(path, contract, max_examples=10):
    contract = check_contract(contract)
    if max_examples < 0:
        raise ValueError("max_examples must not be negative")
    issues = []
    counts = Counter()
    examples = {}

    def fail(column, rule, record=None, count=1):
        key = (column, rule)
        counts[key] += count
        if record is not None and len(examples.setdefault(key, [])) < max_examples:
            examples[key].append(record)

    rules = contract["columns"]
    null_counts = Counter()
    seen = {name: set() for name, rule in rules.items() if rule.get("unique")}
    patterns = {name: re.compile(rule["pattern"]) for name, rule in rules.items() if "pattern" in rule}
    allowed = {name: {str(x) for x in rule["allowed"]} for name, rule in rules.items() if "allowed" in rule}
    count = 0
    with open_csv(path) as (names, records):
        for name in names:
            if name not in rules and not contract.get("allow_extra", True):
                fail(name, "unexpected_column")
        for name, rule in rules.items():
            if name not in names and rule.get("required", True):
                fail(name, "missing_required_column")
        active = [(name, rule) for name, rule in rules.items() if name in names]
        for record, row in records:
            count += 1
            for name, rule in active:
                value = row[name]
                if value == "":
                    null_counts[name] += 1
                    if not rule.get("nullable", True):
                        fail(name, "null_not_allowed", record)
                    continue
                try:
                    parsed = parse_value(value, rule.get("type", "string"))
                except (ValueError, KeyError, OverflowError):
                    fail(name, "invalid_type", record)
                    continue
                if "min" in rule and parsed < rule["min"]:
                    fail(name, "below_minimum", record)
                if "max" in rule and parsed > rule["max"]:
                    fail(name, "above_maximum", record)
                if name in allowed and value not in allowed[name]:
                    fail(name, "not_in_allowed_values", record)
                if name in patterns and not patterns[name].fullmatch(value):
                    fail(name, "pattern_mismatch", record)
                if name in seen:
                    if parsed in seen[name]:
                        fail(name, "duplicate_value", record)
                    seen[name].add(parsed)
        for name, rule in active:
            if count and null_counts[name] / count > rule.get("max_null_fraction", 1):
                fail(name, "null_fraction_exceeded", count=null_counts[name])
    if count < contract.get("min_rows", 0):
        fail("__dataset__", "below_min_rows")
    if count > contract.get("max_rows", float("inf")):
        fail("__dataset__", "above_max_rows")
    for (column, rule), number in sorted(counts.items()):
        issues.append({"column": column, "rule": rule, "count": number,
                       "example_records": examples.get((column, rule), [])})
    return {"passed": not issues, "rows": count, "columns": len(names),
            "issue_count": len(issues), "issues": issues, "engine": "streaming_csv"}


def infer_type(values):
    if not values:
        return "unknown"
    # Integer before boolean: 0/1 can be numeric identifiers.
    for kind in ("integer", "number", "boolean", "date"):
        try:
            for value in values:
                parse_value(value, kind)
            return kind
        except (KeyError, ValueError, OverflowError):
            continue
    return "string"


def profile(path):
    count = 0
    with open_csv(path) as (names, records):
        unique = {name: set() for name in names}
        present = Counter()
        for _, row in records:
            count += 1
            for name in names:
                if row[name]:
                    present[name] += 1
                    unique[name].add(row[name])
    columns = {name: {"type": infer_type(unique[name]),
                     "null_fraction": 1-present[name]/count if count else 0,
                     "distinct_non_null":len(unique[name])} for name in names}
    return {"rows": count, "columns": columns, "engine": "streaming_csv"}


def drift(baseline, current, null_delta=0.10):
    if not 0 <= null_delta <= 1:
        raise ValueError("null_delta must be between 0 and 1")
    old, new = baseline["columns"], current["columns"]
    changes = []
    for name in sorted(old.keys() - new.keys()):
        changes.append({"column": name, "change": "removed"})
    for name in sorted(new.keys() - old.keys()):
        changes.append({"column": name, "change": "added"})
    for name in sorted(old.keys() & new.keys()):
        if old[name]["type"] != new[name]["type"]:
            changes.append({"column": name, "change": "type", "before": old[name]["type"], "after": new[name]["type"]})
        delta = new[name]["null_fraction"] - old[name]["null_fraction"]
        if abs(delta) > null_delta + 1e-12:
            changes.append({"column": name, "change": "null_fraction", "delta": round(delta, 6)})
    return {"passed": not changes, "changes": changes, "baseline_rows": baseline["rows"], "current_rows": current["rows"]}
