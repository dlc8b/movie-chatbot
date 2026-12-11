import unittest

from evaluation.evaluate_movies import (
    build_blind_review,
    read_jsonl,
    read_movies,
    validate_movie_questions,
)


class MovieEvaluationTests(unittest.TestCase):
    def test_questions_cover_40_new_movies_once_each(self):
        from pathlib import Path

        code_dir = Path(__file__).resolve().parent
        movies = read_movies(code_dir / "movies_synthetic_40.json")
        questions = read_jsonl(
            code_dir / "evaluation" / "movies40_questions.jsonl"
        )

        validate_movie_questions(questions, movies)

        answerable = [question for question in questions if question["answerable"]]
        self.assertEqual(len(movies), 40)
        self.assertEqual(len(answerable), 40)
        self.assertEqual(len({question["movie"] for question in answerable}), 40)

    def test_blind_candidate_labels_match_the_private_key(self):
        questions = [{"id": "m1", "question": "Review Film One"}]
        answers = {
            "base": {"m1": "base output"},
            "dpo": {"m1": "dpo output"},
        }

        blind, key = build_blind_review(questions, answers, seed=10)

        self.assertEqual(blind[0]["answer_a"], answers[key["m1"]["A"]]["m1"])
        self.assertEqual(blind[0]["answer_b"], answers[key["m1"]["B"]]["m1"])


if __name__ == "__main__":
    unittest.main()
