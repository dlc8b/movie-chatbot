import unittest

from baseline_bot import make_review


class BaselineBotTests(unittest.TestCase):
    def test_missing_source_url_does_not_break_review(self):
        movie = {
            "title": "Sample Movie",
            "year": "2020",
            "wikipedia": {
                "text": "Sample Movie is a 2020 film.",
                "url": "https://example.com/wiki",
            },
            "omdb": {"Ratings": []},
            "tmdb": {"reviews": [], "url": None},
            "imdb_url": "https://example.com/imdb",
        }

        answer = make_review("Review Sample Movie", [movie])

        self.assertIn("Sample Movie (2020)", answer)
        self.assertIn("https://example.com/imdb", answer)
        self.assertIn("https://example.com/wiki", answer)
        self.assertNotIn("None", answer)


if __name__ == "__main__":
    unittest.main()
