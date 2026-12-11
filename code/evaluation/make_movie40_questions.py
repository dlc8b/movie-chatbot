"""Create one held-out prompt for each of the 40 synthetic movie records."""
import json
from pathlib import Path


EVALUATION_DIR = Path(__file__).resolve().parent
CODE_DIR = EVALUATION_DIR.parent
MOVIES_FILE = CODE_DIR / "movies_synthetic_40.json"
TRAIN_MOVIES_FILE = CODE_DIR / "movies.json"
DPO_DATASET_FILE = CODE_DIR / "dpo_dataset.jsonl"
OUTPUT_FILE = EVALUATION_DIR / "movies40_questions.jsonl"

ABSTENTION_QUESTIONS = (
    {
        "id": "unknown-01",
        "question": "Please review the unsupported movie Zzyzx Road Returns 9.",
        "answerable": False,
    },
    {
        "id": "unknown-02",
        "question": "Please summarize the reviews for the unsupported movie Asdfgh.",
        "answerable": False,
    },
    {
        "id": "unknown-03",
        "question": "What is the current weather in Chicago?",
        "answerable": False,
    },
)


def main():
    movies = json.loads(MOVIES_FILE.read_text(encoding="utf-8"))
    if len(movies) != 40:
        raise SystemExit(f"Expected 40 generated movie records; found {len(movies)}.")
    if any(movie.get("synthetic") is not True for movie in movies):
        raise SystemExit("Expected every evaluation movie to be marked synthetic.")

    titles = [movie["title"] for movie in movies]
    normalized_titles = [title.casefold() for title in titles]
    if len(set(normalized_titles)) != 40:
        raise SystemExit("Generated movie titles must be unique.")

    train_movies = json.loads(TRAIN_MOVIES_FILE.read_text(encoding="utf-8"))
    train_titles = {movie["title"].casefold() for movie in train_movies}
    overlap = sorted(set(normalized_titles) & train_titles)
    if overlap:
        raise SystemExit(
            "Generated movies overlap the training catalog: " + ", ".join(overlap)
        )

    prompts = [
        json.loads(line)["prompt"].casefold()
        for line in DPO_DATASET_FILE.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    trained_titles = [
        title for title in titles
        if any(title.casefold() in prompt for prompt in prompts)
    ]
    if trained_titles:
        raise SystemExit(
            "Generated movie titles occur in DPO training prompts: "
            + ", ".join(trained_titles)
        )

    questions = [
        {
            "id": f"movie-{index:02d}",
            "question": (
                f"Write a sourced review of {movie['title']} ({movie['year']}) "
                "using the provided movie, rating, and audience evidence."
            ),
            "answerable": True,
            "movie": movie["title"],
            "synthetic": True,
        }
        for index, movie in enumerate(movies, start=1)
    ]
    questions.extend(ABSTENTION_QUESTIONS)
    OUTPUT_FILE.write_text(
        "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in questions),
        encoding="utf-8",
    )
    print(
        f"Wrote 40 new-movie prompts and {len(ABSTENTION_QUESTIONS)} "
        f"abstention checks to {OUTPUT_FILE}"
    )


if __name__ == "__main__":
    main()
