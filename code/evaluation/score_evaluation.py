"""Turn completed human review sheets into final evaluation metrics.

For each citation_audit.jsonl row, populate claim_review with objects such as:
  {"claim":"...", "citation_present":true, "supported":true}
For blind_review.jsonl, set winner to A, B, or tie, then run:
  python score_evaluation.py --out evaluation
"""
import argparse
import json
from pathlib import Path

def rows(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()
            if line.strip()]

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=Path("evaluation"))
    args = parser.parse_args()
    metrics_path = args.out / "metrics.json"
    metrics = json.loads(metrics_path.read_text(encoding="utf-8"))
    audit = rows(args.out / "citation_audit.jsonl")
    for model in metrics:
        claims = [claim for row in audit if row["model"] == model
                  for claim in row.get("claim_review", [])]
        cited = [claim for claim in claims if claim.get("citation_present") is True]
        scored = [claim for claim in cited if isinstance(claim.get("supported"), bool)]
        metrics[model]["citation_accuracy"] = (
            sum(claim["supported"] for claim in scored) / len(scored) if scored else None
        )
        metrics[model]["citation_coverage"] = (
            len(cited) / len(claims) if claims else None
        )
        metrics[model]["cited_claims_reviewed"] = len(scored)

    blind = rows(args.out / "blind_review.jsonl")
    key = json.loads((args.out / "blind_key.json").read_text(encoding="utf-8"))
    outcome = {"base_wins": 0, "dpo_wins": 0, "ties": 0}
    for row in blind:
        winner = row.get("winner", "").strip().upper()
        if winner in ("T", "TIE"):
            outcome["ties"] += 1
        elif winner in ("A", "B"):
            model = key[row["question_id"]][winner]
            outcome["base_wins" if model == "base" else "dpo_wins"] += 1
    n = sum(outcome.values())
    outcome["reviewed_questions"] = n
    outcome["base_win_rate"] = outcome["base_wins"] / n if n else None
    outcome["dpo_win_rate"] = outcome["dpo_wins"] / n if n else None
    outcome["tie_rate"] = outcome["ties"] / n if n else None
    report = {"models": metrics, "blind_comparison": outcome}
    (args.out / "scored_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))

if __name__ == "__main__":
    main()
