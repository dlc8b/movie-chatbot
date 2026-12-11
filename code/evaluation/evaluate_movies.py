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


EVALUATION_DIR = Path(__file__).resolve().parent
CODE_DIR = EVALUATION_DIR.parent
sys.path.insert(0, str(CODE_DIR))

ABSTAIN_RE = re.compile(
    r"couldn't find|cannot answer|can't answer|don't have enough|"
    r"insufficient evidence|i must abstain|i will abstain|not enough information",
    re.IGNORECASE,
)


def read_movies(path: Path):
    movies = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(movies, list) or not movies:
        raise ValueError(f"Expected a non-empty movie list in {path}")
    return movies


def validate_movie_questions(questions, movies):
    movie_questions = [question for question in questions if question["answerable"]]
    question_titles = [question.get("movie", "").casefold() for question in movie_questions]
    movie_titles = [movie["title"] for movie in movies]
    normalized_movie_titles = {title.casefold() for title in movie_titles}

    if len(normalized_movie_titles) != len(movie_titles):
        raise ValueError("Evaluation movie titles must be unique.")
    if len(question_titles) < 40 or len(set(question_titles)) < 40:
        raise ValueError("Need at least 40 distinct answerable movie titles.")
    if len(question_titles) != len(set(question_titles)):
        raise ValueError("Use exactly one answerable question per movie.")
    if set(question_titles) != normalized_movie_titles:
        raise ValueError(
            "The answerable questions must contain exactly one prompt for every "
            "movie in the evaluation corpus."
        )

    for question in movie_questions:
        matches = [
            movie for movie in movies
            if movie["title"].casefold() in question["question"].casefold()
        ]
        if (
            len(matches) != 1
            or matches[0]["title"].casefold() != question["movie"].casefold()
        ):
            raise ValueError(
                f"{question['id']} does not resolve uniquely to "
                f"{question['movie']!r}."
            )
    for question in questions:
        if not question["answerable"] and any(
            movie["title"].casefold() in question["question"].casefold()
            for movie in movies
        ):
            raise ValueError(
                f"Unanswerable question {question['id']} matches an evaluation movie."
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


def build_blind_review(movie_questions, answer_map, seed):
    rng = random.Random(seed)
    blind, key = [], {}
    for question in movie_questions:
        base_is_a = bool(rng.choice((0, 1)))
        blind.append({
            "question_id": question["id"],
            "question": question["question"],
            "answer_a": (
                answer_map["base"][question["id"]]
                if base_is_a else answer_map["dpo"][question["id"]]
            ),
            "answer_b": (
                answer_map["dpo"][question["id"]]
                if base_is_a else answer_map["base"][question["id"]]
            ),
            "winner": "",
            "tie": "",
            "notes": "",
        })
        key[question["id"]] = {
            "A": "base" if base_is_a else "dpo",
            "B": "dpo" if base_is_a else "base",
        }
    return blind, key


def run_model_batch(
    model_name, questions_path, movies_path, output_path, max_new_tokens
):
    env = os.environ.copy()
    env["PYTHONUNBUFFERED"] = "1"
    if model_name == "dpo":
        env["MOVIE_DPO_ADAPTER"] = str(CODE_DIR / "movie_dpo_adapter")
    worker_args = [sys.executable, str(Path(__file__).resolve()),
                   "--_worker", model_name,
                   "--_questions", str(Path(questions_path).resolve()),
                   "--_movies", str(Path(movies_path).resolve()),
                   "--_max_new_tokens", str(max_new_tokens),
                   "--_output", str(output_path.resolve())]
    subprocess.run(worker_args, check=True, env=env, cwd=CODE_DIR)


def worker(model_name, questions_path, movies_path, output_path, max_new_tokens):
    questions = read_jsonl(Path(questions_path))
    if model_name == "baseline":
        from baseline_bot import make_review
        movies = read_movies(Path(movies_path))
        answers = {}
        for i, q in enumerate(questions, 1):
            answers[q["id"]] = make_review(q["question"], movies)
            print(f"{model_name}: {i}/{len(questions)}", flush=True)
    else:
        # Load the bot source once per worker so both models use the same
        # generation limit. For the base run, skip adapter auto-loading.
        source_path = CODE_DIR / "llm_bot.py"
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
        movies = read_movies(Path(movies_path))
        answers = {}
        for i, q in enumerate(questions, 1):
            answers[q["id"]] = llm_review(q["question"], movies)
            print(f"{model_name}: {i}/{len(questions)}", flush=True)
    Path(output_path).write_text(json.dumps(answers, ensure_ascii=False), encoding="utf-8")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--questions", type=Path,
        default=EVALUATION_DIR / "movies40_questions.jsonl",
    )
    parser.add_argument(
        "--movies", type=Path, default=CODE_DIR / "movies_synthetic_40.json"
    )
    parser.add_argument("--model", choices=("baseline", "base", "dpo", "both"), default="both")
    parser.add_argument("--out", type=Path, default=EVALUATION_DIR / "movies40_run")
    parser.add_argument("--seed", type=int, default=2026)
    parser.add_argument("--max-new-tokens", type=int, default=180)
    parser.add_argument(
        "--validate-only",
        action="store_true",
        help="Validate the movie set and DPO/catalog disjointness without inference.",
    )
    parser.add_argument("--_worker", choices=("baseline", "base", "dpo"),
                        help=argparse.SUPPRESS)
    parser.add_argument("--_questions", help=argparse.SUPPRESS)
    parser.add_argument("--_movies", help=argparse.SUPPRESS)
    parser.add_argument("--_max_new_tokens", type=int, default=180,
                        help=argparse.SUPPRESS)
    parser.add_argument("--_output", help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args._worker:
        worker(
            args._worker, args._questions, args._movies,
            Path(args._output), args._max_new_tokens,
        )
        return

    questions_path = (
        args.questions if args.questions.is_absolute()
        else CODE_DIR / args.questions
    )
    movies_path = (
        args.movies if args.movies.is_absolute() else CODE_DIR / args.movies
    )
    output_dir = args.out if args.out.is_absolute() else CODE_DIR / args.out
    questions = read_jsonl(questions_path)
    if len(questions) < 40:
        raise SystemExit(f"Need at least 40 held-out questions; found {len(questions)}.")
    if len({q["id"] for q in questions}) != len(questions):
        raise SystemExit("Question IDs must be unique.")
    if any("answerable" not in q or not isinstance(q["answerable"], bool) for q in questions):
        raise SystemExit("Each question needs a boolean answerable field.")
    if any("movie" not in q for q in questions if q["answerable"]):
        raise SystemExit("Each answerable movie question needs a movie title.")

    movies = read_movies(movies_path)
    try:
        validate_movie_questions(questions, movies)
    except ValueError as exc:
        raise SystemExit(str(exc)) from exc

    original_movies = read_movies(CODE_DIR / "movies.json")
    original_titles = {movie["title"].casefold() for movie in original_movies}
    corpus_title_lookup = {movie["title"].casefold() for movie in movies}
    title_overlap = sorted(corpus_title_lookup & original_titles)
    if title_overlap:
        raise SystemExit(
            "Evaluation movies overlap the original catalog: "
            + ", ".join(title_overlap)
        )
    training_file = CODE_DIR / "dpo_dataset.jsonl"
    training_prompts = [
        json.loads(line)["prompt"].casefold()
        for line in training_file.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    trained_titles = [
        movie["title"] for movie in movies
        if any(movie["title"].casefold() in prompt for prompt in training_prompts)
    ]
    if trained_titles:
        raise SystemExit(
            "Evaluation movie titles occur in DPO training prompts: "
            + ", ".join(trained_titles)
        )

    if args.validate_only:
        print(
            f"Validated {len(movies)} distinct movies, "
            f"{sum(question['answerable'] for question in questions)} "
            f"answerable prompts, and "
            f"{sum(not question['answerable'] for question in questions)} "
            "abstention prompts. No exact title overlap with catalog or DPO data."
        )
        return

    output_dir.mkdir(parents=True, exist_ok=True)
    answer_map = {}
    model_names = ("baseline",) if args.model == "baseline" else (
        ("base",) if args.model == "base" else
        (("dpo",) if args.model == "dpo" else ("base", "dpo"))
    )
    for name in model_names:
        output_path = output_dir / f"_{name}_answers.json"
        run_model_batch(
            name, questions_path, movies_path, output_path, args.max_new_tokens
        )
        answers = json.loads(output_path.read_text(encoding="utf-8"))
        answer_map[name] = answers
        print(name, json.dumps(answer_metrics(questions, answers), indent=2))

    # Blind comparison: opaque randomized labels are independent of model name.
    if "base" in answer_map and "dpo" in answer_map:
        movie_questions = [q for q in questions if q["answerable"]]
        blind, key = build_blind_review(movie_questions, answer_map, args.seed)
        write_jsonl(output_dir / "blind_review.jsonl", blind)
        (output_dir / "blind_key.json").write_text(
            json.dumps(key, indent=2), encoding="utf-8"
        )
        print(f"Blind sheet and private key written under {output_dir}; do not reveal the key before scoring.")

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
    write_jsonl(output_dir / "citation_audit.jsonl", audit)
    summary = {model: answer_metrics(questions, answers) for model, answers in answer_map.items()}
    (output_dir / "metrics.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    write_jsonl(output_dir / "model_answers.jsonl", [
        {"model": model, "question_id": q["id"], "answer": answers[q["id"]]}
        for model, answers in answer_map.items() for q in questions
    ])


if __name__ == "__main__":
    main()
