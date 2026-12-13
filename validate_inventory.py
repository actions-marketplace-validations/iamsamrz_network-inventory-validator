"""Validate a CSV inventory before handing it over to operations."""

import argparse
import csv
import sys
from pathlib import Path


def validate(path: Path) -> list[str]:
    issues = []
    first_seen = {}
    with path.open(encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source, strict=True)
        headers = reader.fieldnames or []
        if len(headers) != len(set(headers)):
            return ["CSV contains duplicate column names."]
        missing = {"site_id", "owner"} - set(headers)
        if missing:
            return [f"Missing required columns: {', '.join(sorted(missing))}."]
        found_record = False
        for row in reader:
            found_record = True
            line = reader.line_num
            if None in row or any(value is None for value in row.values()):
                issues.append(f"Line {line}: field count does not match the header.")
                continue
            site_id = row["site_id"].strip()
            if not site_id:
                issues.append(f"Line {line}: missing site ID.")
            elif site_id in first_seen:
                issues.append(
                    f"Line {line}: duplicate site ID {site_id!r} "
                    f"(first seen on line {first_seen[site_id]})."
                )
            else:
                first_seen[site_id] = line

            if not row["owner"].strip():
                issues.append(f"Line {line}: missing owner.")

    if not found_record:
        issues.append("Inventory has no records.")
    return issues


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inventory", type=Path, help="Path to a UTF-8 CSV file")
    args = parser.parse_args()

    try:
        issues = validate(args.inventory)
    except (OSError, UnicodeError, csv.Error) as error:
        print(f"Could not read inventory: {error}", file=sys.stderr)
        return 2

    if issues:
        print("\n".join(issues), file=sys.stderr)
        return 1
    print("Inventory passed validation.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
