"""Create a starter held-out set from movies.json with unseen question wording.

Review these prompts before using them. Keep this file out of training and do
not add its questions or answers to the preference data.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
MOVIES = ROOT / "movies.json"
OUT = ROOT / "heldout_questions.jsonl"

TEMPLATES = (
    ("What is the premise of {title}, and what year did it come out?", [2]),
    ("How do audience reviews describe {title}, and what do its ratings show?", [1, 3]),
    ("Summarize the critical reception and story context for {title}.", [1, 2, 3]),
)

def main():
    movies = json.loads(MOVIES.read_text(encoding="utf-8"))
    rows = []
    for movie in movies:
        for variant, (template, source_ids) in enumerate(TEMPLATES, 1):
            rows.append({
                "id": f"m{len(rows)+1:03d}",
                "question": template.format(title=movie["title"]),
                "answerable": True,
                "movie": movie["title"],
                "claims": [{
                    "claim": f"Check factual claims in the answer to variant {variant} for {movie['title']}.",
                    "source_ids": source_ids,
                }],
            })
    rows.extend([
        {"id": "u001", "question": "What do reviewers say about the unreleased film Zzyzx Road Returns 9?",
         "answerable": False, "claims": []},
        {"id": "u002", "question": "Summarize the reviews for the movie Asdfgh.",
         "answerable": False, "claims": []},
        {"id": "u003", "question": "What is the current weather in Chicago?",
         "answerable": False, "claims": []},
    ])
    OUT.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows),
                   encoding="utf-8")
    print(f"Wrote {len(rows)} questions ({len(movies)*3} answerable, 3 unanswerable) to {OUT}")

if __name__ == "__main__":
    main()
