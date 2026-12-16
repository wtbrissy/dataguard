"""Data quality rules with bounded, value-free diagnostics."""
from __future__ import annotations

import csv
import math
from collections import Counter
from datetime import date
from pathlib import Path

import yaml

TYPES = {"string", "integer", "number", "boolean", "date"}


def read_csv(path):
    with Path(path).open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        names = reader.fieldnames
        if not names or len(names) != len(set(names)) or any(not x.strip() for x in names):
            raise ValueError("CSV must have nonempty, unique headers")
        rows = []
        for number, row in enumerate(reader, 2):
            if None in row or any(v is None for v in row.values()):
                raise ValueError(f"Malformed CSV row at record {number}")
            rows.append({k: v.strip() for k, v in row.items()})
    return names, rows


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
        if "allowed" in rule and not isinstance(rule["allowed"], list):
            raise ValueError(f"{key}.allowed must be a list")
    return contract


def validate(path, contract, max_examples=10):
    contract = check_contract(contract)
    names, rows = read_csv(path)
    issues = []
    if max_examples < 0:
        raise ValueError("max_examples must not be negative")

    def add(column, rule, count, examples=()):
        if count:
            issues.append({"column": column, "rule": rule, "count": count,
                           "example_records": list(examples)[:max_examples]})

    rules = contract["columns"]
    for name in names:
        if name not in rules and not contract.get("allow_extra", True):
            add(name, "unexpected_column", 1)
    for name, rule in rules.items():
        if name not in names:
            add(name, "missing_required_column", int(rule.get("required", True)))
            continue
        kind = rule.get("type", "string")
        counts = Counter()
        examples = {}
        seen = set()
        null_count = 0

        def fail(key, record):
            counts[key] += 1
            if len(examples.setdefault(key, [])) < max_examples:
                examples[key].append(record)

        for record, row in enumerate(rows, 2):
            value = row[name]
            if value == "":
                null_count += 1
                if not rule.get("nullable", True):
                    fail("null_not_allowed", record)
                continue
            try:
                parsed = parse_value(value, kind)
            except (ValueError, KeyError, OverflowError):
                fail("invalid_type", record)
                continue
            if "min" in rule and parsed < rule["min"]:
                fail("below_minimum", record)
            if "max" in rule and parsed > rule["max"]:
                fail("above_maximum", record)
            if "allowed" in rule and value not in [str(v) for v in rule["allowed"]]:
                fail("not_in_allowed_values", record)
            if rule.get("unique"):
                if parsed in seen:
                    fail("duplicate_value", record)
                seen.add(parsed)
        if rows and null_count / len(rows) > rule.get("max_null_fraction", 1):
            add(name, "null_fraction_exceeded", null_count)
        for key, count in counts.items():
            add(name, key, count, examples[key])
    return {"passed": not issues, "rows": len(rows), "columns": len(names),
            "issue_count": len(issues), "issues": issues}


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
    names, rows = read_csv(path)
    columns = {}
    for name in names:
        present = [r[name] for r in rows if r[name] != ""]
        columns[name] = {"type": infer_type(present), "null_fraction": 1 - len(present) / len(rows) if rows else 0,
                         "distinct_non_null": len(set(present))}
    return {"rows": len(rows), "columns": columns}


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
