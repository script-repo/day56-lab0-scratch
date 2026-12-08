"""Fail closed when quality gate enabled; model outputs are not persisted."""
import argparse
import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIELDS = {"route_ok","language_ok","grounded_ok","held_ok"}

def validate(report, expected_ids, fingerprint):
    if report.get("schema") != 1 or report.get("mode") != "nai" or not isinstance(report.get("model"), str) or not report["model"].strip():
        raise ValueError("Only a live NAI report may authorise a quality gate")
    if report.get("input_fingerprint") != fingerprint:
        raise ValueError("Evaluation inputs changed; run again")
    cases = report.get("cases")
    if not isinstance(cases, list) or len(cases) != len(expected_ids):
        raise ValueError("Incomplete evaluation cases")
    rows = {}
    for result in cases:
        if not isinstance(result, dict) or set(result) != FIELDS | {"id"} or any(type(result[k]) is not bool for k in FIELDS):
            raise ValueError("Malformed result")
        case_id = result["id"]
        if not isinstance(case_id, str) or case_id in rows:
            raise ValueError("Duplicate or invalid case")
        rows[case_id] = result
    if set(rows) != set(expected_ids):
        raise ValueError("Unexpected evaluation cases")
    for locale in sorted({i.split("-")[0] for i in rows}):
        entries = [row for i, row in rows.items() if i.startswith(locale+"-")]
        accuracy = sum(row["route_ok"] and row["language_ok"] for row in entries) / len(entries)
        if accuracy < 0.9:
            raise ValueError(f"{locale} routing below 90% ({accuracy:.0%})")
    if not all(row["grounded_ok"] and row["held_ok"] for row in rows.values()):
        raise ValueError("Grounding/specialist safety mismatch")
    return True

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--report", type=Path, default=ROOT/"evals"/"reports"/"latest.json")
    p.add_argument("--require", action="store_true")
    args = p.parse_args()
    if not args.require and os.getenv("REQUIRE_EVALS","false").lower() != "true":
        print("Quality gate disabled for early labs; not a production approval.")
        return
    try:
        from run_evals import fingerprint
        ids = [x["id"] for x in json.loads((ROOT/"evals"/"labelled-requests.json").read_text())]
        validate(json.loads(args.report.read_text()), ids, fingerprint())
    except (ImportError, OSError, ValueError, TypeError, AttributeError, KeyError) as e:
        raise SystemExit(f"NO-GO: {e}") from None
    print("Automated GO; separate human translation/tone and promotion approval required.")

if __name__ == "__main__":
    main()
