"""Select 37 answerable and 3 unanswerable prompts for a paired blind run."""
import json
from pathlib import Path

source = Path("heldout_questions.jsonl")
target = Path("blind40_questions.jsonl")
rows = [json.loads(line) for line in source.read_text(encoding="utf-8").splitlines() if line.strip()]
answerable = [row for row in rows if row["answerable"]]
unanswerable = [row for row in rows if not row["answerable"]]
if len(answerable) < 37 or len(unanswerable) < 3:
    raise SystemExit("Need at least 37 answerable and 3 unanswerable questions.")
selected = answerable[:37] + unanswerable[:3]
target.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in selected), encoding="utf-8")
print(f"Wrote {len(selected)} questions to {target} (37 answerable, 3 unanswerable).")
