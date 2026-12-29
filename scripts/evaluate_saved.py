"""Recompute the submitted metrics from saved test outputs; no new inference."""
import csv
import json
import re
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).resolve().parents[1] / "results"
FIELDS = ("category", "priority", "sentiment", "recommended_action", "tool_required", "escalation")


def load(name):
    with (ROOT / name).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


base, fine = load("base_model_results.csv"), load("fine_tuned_model_results.csv")
assert len(base) == len(fine) == 200
assert all((a["customer_message"], a["expected"]) == (b["customer_message"], b["expected"])
           for a, b in zip(base, fine))

def decoded(row):
    try:
        return json.loads(row["raw_response"])
    except json.JSONDecodeError:
        found = re.search(r"\{.*\}", row["raw_response"], re.S)
        try:
            return json.loads(found.group()) if found else {}
        except json.JSONDecodeError:
            return {}


def metrics(rows):
    values = {"Strict JSON schema validity": mean(r["valid_json_schema"] == "True" for r in rows)}
    for field in FIELDS:
        values[f"{field} accuracy (JSON extracted)"] = mean(
            decoded(r).get(field) == json.loads(r["expected"])[field] for r in rows)
    values["Mean latency (seconds)"] = mean(float(r["latency_seconds"]) for r in rows)
    positives = [r for r in rows if json.loads(r["expected"])["escalation"] is True]
    values["Escalation recall"] = (mean(decoded(r).get("escalation") is True for r in positives)
                                  if positives else None)
    return values


def audit_metrics(model):
    audited = [r for r in load("response_quality_audit.csv") if r["model"] == model]
    assert len(audited) == 40
    return {"Response quality (40; AI review)": mean(int(r["response_quality_0_to_2"]) / 2 for r in audited),
            "Unsupported-claim rate (40; AI review)": mean(int(r["unsupported_claim"]) for r in audited)}


b = metrics(base) | audit_metrics(base[0]["model"])
f = metrics(fine) | audit_metrics(fine[0]["model"])
out = ROOT / "model_comparison.csv"
with out.open("w", newline="", encoding="utf-8") as handle:
    writer = csv.writer(handle)
    writer.writerow(["Metric", "Base Model", "Fine-tuned Model", "Difference"])
    for name in b:
        writer.writerow([name, b[name], f[name], None if b[name] is None else f[name]-b[name]])
        print(name, b[name], f[name])
print("Saved", out.name)
