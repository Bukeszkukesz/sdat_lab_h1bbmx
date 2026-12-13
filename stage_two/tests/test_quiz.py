import unittest
from unittest import mock

import quiz
from test_loader import make_q


def qs(*difficulties):
    return [make_q(i, "B", d) for i, d in enumerate(difficulties)]


class CheckingTests(unittest.TestCase):
    def test_normalization(self):
        q = make_q()
        self.assertTrue(quiz.is_correct(q, " b "))
        self.assertFalse(quiz.is_correct(q, "a"))
        for bad in ["", " ", "Z", "BB", None]:
            self.assertFalse(quiz.is_correct(q, bad))


class WeightedScoreTests(unittest.TestCase):
    def test_each_weight(self):
        for diff, w in [("easy", 1), ("medium", 2), ("hard", 3)]:
            self.assertEqual(quiz.weight_of(make_q(difficulty=diff)), w)

    def test_incorrect_earns_zero(self):
        self.assertEqual(quiz.weighted_score(qs("hard", "easy"), [False, False]), (0, 4, 0))

    def test_mixed(self):
        questions = qs("easy", "medium", "hard", "hard", "easy")  # max 10
        self.assertEqual(quiz.weighted_score(questions, [True, True, False, True, False]),
                         (6, 10, 60))

    def test_seven_of_ten(self):
        questions = qs("hard", "hard", "medium", "easy", "easy")  # max 10
        self.assertEqual(quiz.weighted_score(questions, [True, True, False, True, False]),
                         (7, 10, 70))

    def test_rounding_half_up(self):
        eight_easy = qs(*["easy"] * 8)
        self.assertEqual(quiz.weighted_score(eight_easy, [True] + [False] * 7)[2], 13)  # 12.5
        self.assertEqual(quiz.weighted_score(qs("easy", "easy", "easy"), [True, False, False])[2], 33)


class FileBackedGameTests(unittest.TestCase):
    def test_full_game(self):
        questions = qs("easy", "medium", "hard", "easy", "medium")  # max 9
        out = []
        with mock.patch("builtins.input", side_effect=["b", "A", " B ", "", "B"]) as fake:
            results = quiz.run_quiz(questions, output_fn=out.append)
        text = "\n".join(out)
        self.assertEqual(results, [True, False, True, False, True])
        self.assertEqual(fake.call_count, 5)
        for q in questions:
            self.assertEqual(text.count(q["question"]), 1)
            for label in "ABCD":
                self.assertIn(f"{label}) ", text)
        self.assertIn("The correct answer is B) b", text)
        self.assertIn("3 out of 5 correctly", text)
        self.assertIn("Weighted score: 6 out of 9 (67%)", text)


if __name__ == "__main__":
    unittest.main()
