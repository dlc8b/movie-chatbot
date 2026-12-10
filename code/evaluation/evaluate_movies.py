"""Held-out, blind evaluation runner for movie-chatbot-main/code.

Run this file from the project's code directory:
    python evaluate_movies.py --questions heldout_questions.jsonl

Each JSONL question needs: id, question, answerable, and (when answerable)
movie. For claim-level citation review, add claims: [{claim, source_ids}].
Source IDs refer to [1], [2], [3] in llm_bot.build_evidence.
"""
from __future__ import annotations

import argparse
import json
import random
import re
import os
import subprocess
import sys
from pathlib import Path


ABSTAIN_RE = re.compile(
    r"couldn't find|cannot answer|can't answer|don't have enough|"
    r"insufficient evidence|i must abstain|i will abstain|not enough information",
    re.IGNORECASE,
)


def read_jsonl(path: Path):
    rows = []
    for line_no, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError as exc:
            raise ValueError(f"Invalid JSON on line {line_no} of {path}") from exc
        if not isinstance(row, dict) or not row.get("id") or not row.get("question"):
            raise ValueError(f"Line {line_no} needs an object with id and question")
        rows.append(row)
    return rows


def write_jsonl(path: Path, rows):
    path.write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in rows),
                    encoding="utf-8")


def answer_metrics(questions, answers):
    """Return rates over answerable and unanswerable examples separately."""
    yes = [q for q in questions if q["answerable"]]
    no = [q for q in questions if not q["answerable"]]
    answered = lambda q: not bool(ABSTAIN_RE.search(answers[q["id"]]))
    answer_rate = sum(answered(q) for q in yes) / len(yes) if yes else None
    abstain_rate = sum(not answered(q) for q in no) / len(no) if no else None
    overall_abstain = sum(not answered(q) for q in questions) / len(questions)
    return {"answerable_n": len(yes), "unanswerable_n": len(no),
            "answer_rate": answer_rate, "abstain_rate_on_unanswerable": abstain_rate,
            "overall_abstain_rate": overall_abstain}


def run_model_batch(model_name, questions_path, output_path, max_new_tokens):
    env = os.environ.copy()
    env["PYTHONUNBUFFERED"] = "1"
    worker_args = [sys.executable, str(Path(__file__).resolve()),
                   "--_worker", model_name,
                   "--_questions", str(Path(questions_path).resolve()),
                   "--_max_new_tokens", str(max_new_tokens),
                   "--_output", str(output_path.resolve())]
    subprocess.run(worker_args, check=True, env=env, cwd=Path(__file__).resolve().parent)


def worker(model_name, questions_path, output_path, max_new_tokens):
    questions = read_jsonl(Path(questions_path))
    if model_name == "baseline":
        from baseline_bot import load_movies, make_review
        movies = load_movies()
        # Some bundled records have null source URLs, while baseline_bot
        # concatenates these fields directly when formatting its citations.
        for movie in movies:
            movie["imdb_url"] = movie.get("imdb_url") or ""
            movie.setdefault("wikipedia", {})["url"] = (
                movie.get("wikipedia", {}).get("url") or ""
            )
            movie.setdefault("tmdb", {})["url"] = movie.get("tmdb", {}).get("url") or ""
        answers = {}
        for i, q in enumerate(questions, 1):
            answers[q["id"]] = make_review(q["question"], movies)
            print(f"{model_name}: {i}/{len(questions)}", flush=True)
    else:
        # Load the bot source once per worker so both models use the same
        # generation limit. For the base run, skip adapter auto-loading.
        source_path = Path(__file__).with_name("llm_bot.py")
        source = source_path.read_text(encoding="utf-8")
        if model_name == "base":
            source = source.replace(
                "if adapter_override and not adapter_dir.exists():",
                'if adapter_override and adapter_override != "__disable_adapter__" and not adapter_dir.exists():',
            ).replace(
                "if adapter_dir.exists():",
                'if adapter_dir.exists() and adapter_override != "__disable_adapter__":',
            )
            os.environ["MOVIE_DPO_ADAPTER"] = "__disable_adapter__"
        source = source.replace(
            '"max_new_tokens": 180,',
            f'"max_new_tokens": {int(max_new_tokens)},',
        )
        namespace = {"__file__": str(source_path), "__name__": "llm_bot_eval"}
        exec(compile(source, str(source_path), "exec"), namespace)
        llm_review = namespace["llm_review"]
        from baseline_bot import load_movies
        movies = load_movies()
        answers = {}
        for i, q in enumerate(questions, 1):
            answers[q["id"]] = llm_review(q["question"], movies)
            print(f"{model_name}: {i}/{len(questions)}", flush=True)
    Path(output_path).write_text(json.dumps(answers, ensure_ascii=False), encoding="utf-8")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--questions", type=Path, default=Path("heldout_questions.jsonl"))
    parser.add_argument("--model", choices=("baseline", "base", "dpo", "both"), default="both")
    parser.add_argument("--out", type=Path, default=Path("evaluation"))
    parser.add_argument("--seed", type=int, default=2026)
    parser.add_argument("--max-new-tokens", type=int, default=180)
    parser.add_argument("--_worker", choices=("baseline", "base", "dpo"),
                        help=argparse.SUPPRESS)
    parser.add_argument("--_questions", help=argparse.SUPPRESS)
    parser.add_argument("--_max_new_tokens", type=int, default=180,
                        help=argparse.SUPPRESS)
    parser.add_argument("--_output", help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args._worker:
        worker(args._worker, args._questions, Path(args._output), args._max_new_tokens)
        return

    questions = read_jsonl(args.questions)
    if len(questions) < 40:
        raise SystemExit(f"Need at least 40 held-out questions; found {len(questions)}.")
    if len({q["id"] for q in questions}) != len(questions):
        raise SystemExit("Question IDs must be unique.")
    if any("answerable" not in q or not isinstance(q["answerable"], bool) for q in questions):
        raise SystemExit("Each question needs a boolean answerable field.")
    if not any(q["answerable"] for q in questions) or not any(not q["answerable"] for q in questions):
        raise SystemExit("Include both answerable and unanswerable questions.")

    args.out.mkdir(parents=True, exist_ok=True)
    answer_map = {}
    model_names = ("baseline",) if args.model == "baseline" else (
        ("base",) if args.model == "base" else
        (("dpo",) if args.model == "dpo" else ("base", "dpo"))
    )
    for name in model_names:
        output_path = args.out / f"_{name}_answers.json"
        run_model_batch(name, args.questions, output_path, args.max_new_tokens)
        answers = json.loads(output_path.read_text(encoding="utf-8"))
        answer_map[name] = answers
        print(name, json.dumps(answer_metrics(questions, answers), indent=2))

    # Blind comparison: opaque randomized labels are independent of model name.
    if "base" in answer_map and "dpo" in answer_map:
        rng = random.Random(args.seed)
        blind, key = [], {}
        for q in questions:
            label_a, label_b = ("A", "B") if rng.choice((0, 1)) else ("B", "A")
            blind.append({"question_id": q["id"], "question": q["question"],
                          "answer_a": answer_map["base"][q["id"]] if label_a == "A" else answer_map["dpo"][q["id"]],
                          "answer_b": answer_map["base"][q["id"]] if label_b == "B" else answer_map["dpo"][q["id"]],
                          "winner": "", "tie": "", "notes": ""})
            key[q["id"]] = {label_a: "base", label_b: "dpo"}
        write_jsonl(args.out / "blind_review.jsonl", blind)
        (args.out / "blind_key.json").write_text(json.dumps(key, indent=2), encoding="utf-8")
        print(f"Blind sheet and private key written under {args.out}; do not reveal the key before scoring.")

    # A human audits each answer's factual claims and citation support. For each
    # annotated claim, mark supported=1 only if cited source content entails it.
    audit = []
    for model, answers in answer_map.items():
        for q in questions:
            audit.append({"model": model, "question_id": q["id"],
                          "answer": answers[q["id"]],
                          "claim_review": [],
                          "reviewer_instruction": (
                              "Add one entry to claim_review for each factual claim; "
                              "include the exact claim, citation(s), and set supported=true "
                              "only when the cited source entails it. Also count claims with citations."
                          ),
                          "citation_accuracy": "", "notes": ""})
    write_jsonl(args.out / "citation_audit.jsonl", audit)
    summary = {model: answer_metrics(questions, answers) for model, answers in answer_map.items()}
    (args.out / "metrics.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    write_jsonl(args.out / "model_answers.jsonl", [
        {"model": model, "question_id": q["id"], "answer": answers[q["id"]]}
        for model, answers in answer_map.items() for q in questions
    ])


if __name__ == "__main__":
    main()
