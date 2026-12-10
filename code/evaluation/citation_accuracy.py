"""Citation coverage/support audit for the movie chatbot's saved answers.

Run from the archive's code directory:
  python citation_accuracy.py --questions heldout_questions.jsonl \
      --answers evaluation/model_answers.jsonl --movies movies.json

The automatic result is a lexical support screen, not a semantic entailment
model. It is designed to flag claims for review. The JSONL review sheet records
each claim, citation IDs, evidence text, and the screen's decision.
"""
import argparse
import json
import re
from pathlib import Path

STOP = set("a an the and or but if then this that these those is are was were be been being of to in on at by for from with as it its their they he she we you i movie film review rating audience overall says said".split())
WORD = re.compile(r"[a-z0-9]+", re.I)
REF = re.compile(r"\[(\d+)\]")
URL = re.compile(r"https?://\S+")

def read_jsonl(path):
    return [json.loads(line) for line in Path(path).read_text(encoding="utf-8").splitlines() if line.strip()]

def words(text):
    return {w.lower() for w in WORD.findall(text) if w.lower() not in STOP and len(w) > 1}

def evidence_for(movie):
    ratings = movie.get("omdb", {}).get("Ratings", [])
    ratings_text = " ".join(f"{r.get('Source','')}: {r.get('Value','')}" for r in ratings)
    wiki = movie.get("wikipedia", {}).get("text", "")
    reviews = " ".join(r.get("text", "") for r in movie.get("tmdb", {}).get("reviews", []))
    return {
        "1": (ratings_text, movie.get("imdb_url") or ""),
        "2": (wiki, movie.get("wikipedia", {}).get("url") or ""),
        "3": (reviews, movie.get("tmdb", {}).get("url") or ""),
    }

def overlap_support(claim, evidence):
    claim_words = words(REF.sub("", claim))
    evidence_words = words(evidence)
    if not claim_words:
        return 0.0
    # Numbers and years are high-signal facts: a cited source must contain
    # every number stated by the claim.
    nums = set(re.findall(r"\b\d+(?:\.\d+)?\b", claim))
    source_nums = set(re.findall(r"\b\d+(?:\.\d+)?\b", evidence))
    if nums - source_nums:
        return 0.0
    return len(claim_words & evidence_words) / len(claim_words)

def split_claims(answer):
    # Keep citations attached to their sentence and ignore the standalone
    # Sources/URL line, which is not itself a factual claim.
    claims = []
    for line in answer.splitlines():
        line = line.strip()
        if not line or line.lower().startswith(("sources:", "source:")):
            continue
        section = ""
        match = re.match(r"^([A-Za-z][A-Za-z ]{1,45}):\s*(.*)$", line)
        if match:
            section, line = match.group(1).strip().casefold(), match.group(2)
        for chunk in re.split(r"(?<=[.!?])\s+", line):
            chunk = chunk.strip(" \t-*•")
            if len(words(chunk)) >= 3 or re.search(r"\b\d+(?:\.\d+)?\s*/\s*10\b", chunk):
                claims.append((chunk, section))
    return claims

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--questions", type=Path, default=Path("heldout_questions.jsonl"))
    ap.add_argument("--answers", type=Path, default=Path("evaluation/model_answers.jsonl"))
    ap.add_argument("--movies", type=Path, default=Path("movies.json"))
    ap.add_argument("--out", type=Path, default=Path("evaluation"))
    ap.add_argument("--threshold", type=float, default=0.50)
    args = ap.parse_args()

    questions = {q["id"]: q for q in read_jsonl(args.questions)}
    movies = json.loads(args.movies.read_text(encoding="utf-8"))
    by_title = {m["title"].casefold(): m for m in movies}
    answer_rows = read_jsonl(args.answers)
    audits = []
    stats = {}
    for row in answer_rows:
        q = questions[row["question_id"]]
        if not q.get("answerable"):
            continue
        movie = by_title.get(q.get("movie", "").casefold())
        if movie is None:
            continue
        sources = evidence_for(movie)
        answer = row["answer"]
        source_line = next((line for line in answer.splitlines()
                            if line.strip().lower().startswith("sources:")), "")
        for claim, section in split_claims(answer):
            refs = list(dict.fromkeys(REF.findall(claim)))
            if not refs:
                # The starter baseline lists URLs once at the end rather
                # than attaching bracket numbers to each claim.
                expected = (
                    ["2"] if section == "summary" else
                    ["1"] if section in ("overall rating", "note") else
                    ["3"] if section == "audience review" else []
                )
                if expected and sources[expected[0]][1] and sources[expected[0]][1] in source_line:
                    refs = expected
            claim_words = words(REF.sub("", claim))
            source_scores = {
                ref: round(overlap_support(claim, sources[ref][0]), 3)
                for ref in refs if ref in sources and sources[ref][0]
            }
            supported = bool(source_scores) and max(source_scores.values()) >= args.threshold
            valid_link = any(sources[ref][1] for ref in source_scores)
            audits.append({
                "model": row.get("model", "unknown"),
                "question_id": row["question_id"],
                "claim": claim,
                "section": section,
                "citation_ids": refs,
                "citation_present": bool(refs),
                "source_url_present": valid_link,
                "source_evidence": {ref: sources[ref][0] for ref in source_scores},
                "overlap_scores": source_scores,
                "auto_support_screen": supported,
                "review_supported": "",
                "review_notes": "",
            })

    for model in sorted({a["model"] for a in audits}):
        subset = [a for a in audits if a["model"] == model]
        cited = [a for a in subset if a["citation_present"]]
        screen_pass = [a for a in cited if a["auto_support_screen"]]
        stats[model] = {
            "claims_screened": len(subset),
            "claims_with_attributable_citations": len(cited),
            "citation_coverage": len(cited) / len(subset) if subset else None,
            "cited_claims_passing_overlap_screen": len(screen_pass),
            "automated_support_rate_screen": len(screen_pass) / len(cited) if cited else None,
            "threshold": args.threshold,
            "interpretation": "Lexical overlap screening only; manually verify entailment before reporting as citation accuracy.",
        }

    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "citation_support_screen.json").write_text(json.dumps(stats, indent=2), encoding="utf-8")
    with (args.out / "citation_claim_review.jsonl").open("w", encoding="utf-8") as f:
        for audit in audits:
            f.write(json.dumps(audit, ensure_ascii=False) + "\n")
    print(json.dumps(stats, indent=2))

if __name__ == "__main__":
    main()
