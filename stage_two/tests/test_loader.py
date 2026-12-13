import copy
import json
import os
import tempfile
import unittest

from loader import QuizDataError, load_questions


def make_q(i=0, correct="B", difficulty="easy"):
    return {"question": f"Q{i}?", "options": {"A": "a", "B": "b", "C": "c", "D": "d"},
            "correct_answer": correct, "difficulty": difficulty}


def valid_data(n=5):
    return {"questions": [make_q(i) for i in range(n)]}


class LoaderTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)

    def write(self, data, raw=False):
        path = os.path.join(self.dir.name, "q.json")
        with open(path, "w", encoding="utf-8") as f:
            f.write(data if raw else json.dumps(data))
        return path

    def test_load_valid(self):
        qs = load_questions(self.write(valid_data(6)))
        self.assertEqual(len(qs), 6)
        self.assertEqual(qs[0]["correct_answer"], "B")
        self.assertEqual(qs[0]["difficulty"], "easy")
        self.assertEqual(list(qs[0]["options"]), ["A", "B", "C", "D"])

    def test_missing_file(self):
        with self.assertRaisesRegex(QuizDataError, "not found"):
            load_questions(os.path.join(self.dir.name, "nope.json"))

    def test_unreadable_path_is_directory(self):
        with self.assertRaises(QuizDataError):
            load_questions(self.dir.name)

    def test_invalid_json(self):
        with self.assertRaisesRegex(QuizDataError, "Invalid JSON"):
            load_questions(self.write("{not json", raw=True))

    def test_missing_questions_key(self):
        with self.assertRaises(QuizDataError):
            load_questions(self.write({"other": []}))

    def test_too_few_questions(self):
        with self.assertRaisesRegex(QuizDataError, "at least 5"):
            load_questions(self.write(valid_data(4)))

    def _bad(self, mutate, pattern):
        data = valid_data()
        mutate(data["questions"][2])
        with self.assertRaisesRegex(QuizDataError, pattern):
            load_questions(self.write(data))

    def test_missing_fields(self):
        for field in ["question", "options", "correct_answer", "difficulty"]:
            self._bad(lambda q, f=field: q.pop(f), "Question 3")

    def test_blank_question_text(self):
        self._bad(lambda q: q.update(question="  "), "question text")

    def test_wrong_number_of_options(self):
        self._bad(lambda q: q["options"].pop("D"), "four options")
        self._bad(lambda q: q["options"].update(E="e"), "four options")

    def test_wrong_option_labels(self):
        def relabel(q):
            q["options"] = {"A": "a", "B": "b", "C": "c", "X": "x"}
        self._bad(relabel, "four options")

    def test_invalid_correct_answer(self):
        self._bad(lambda q: q.update(correct_answer="E"), "correct_answer")
        self._bad(lambda q: q.update(correct_answer="b"), "correct_answer")

    def test_unsupported_difficulty(self):
        self._bad(lambda q: q.update(difficulty="impossible"), "difficulty")

    def test_bundled_question_file_is_valid(self):
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "quiz_questions.json")
        self.assertGreaterEqual(len(load_questions(path)), 5)


if __name__ == "__main__":
    unittest.main()
