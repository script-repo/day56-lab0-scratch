"""Run fixture or live NAI quality checks over the committed independent oracle."""
import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from app.router import route, KB, ALT

def fingerprint():
    h = hashlib.sha256()
    files = [ROOT/"data"/"knowledge.json", ROOT/"evals"/"labelled-requests.json", *sorted((ROOT/"app").glob("*.py"))]
    for file in files:
        h.update(str(file.relative_to(ROOT)).encode()+b"\0")
        h.update(file.read_bytes())
    return h.hexdigest()

def run(mode):
    model = None
    if mode == "nai":
        from app.model import configuration
        _, _, model = configuration()
    rows = json.loads((ROOT/"evals"/"labelled-requests.json").read_text())
    records = []
    for x in rows:
        r = route(x["message"], mode=mode)
        article = KB.get(x["topic"], {})
        locale = x["language"]
        flags = {
            "route_ok": r["topic"] == x["topic"] and r["department"] == x["department"],
            "language_ok": not x["source"] or r["language"] == locale,
            "grounded_ok": r["source"] == x["source"] and (
                r["reply"] == article["reply"].get(locale) if x["source"] else not r["reply"]),
            "held_ok": bool(x["source"]) or not r["reply"],
        }
        # Translation semantic accuracy and tone require explicit human review, not a string-length check.
        records.append(dict(id=x["id"], **flags))
    return dict(schema=1, mode=mode, model=model, input_fingerprint=fingerprint(), cases=records)

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--mode", choices=["fixture","nai"], default="fixture")
    p.add_argument("--out", type=Path, required=True)
    args = p.parse_args()
    out = run(args.mode)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(out, indent=2)+"\n")
    print(f'{out["mode"]}: {len(out["cases"])} cases written to {args.out}')
