"""Stage 2: file-backed quiz with difficulty-weighted scoring."""
import os
import sys

from loader import LABELS, QuizDataError, load_questions

WEIGHTS = {"easy": 1, "medium": 2, "hard": 3}
DEFAULT_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            "..", "quiz_questions.json")


def normalize_answer(raw):
    if raw is None:
        return None
    value = str(raw).strip().upper()
    return value if value in LABELS else None


def is_correct(question, raw):
    selected = normalize_answer(raw)
    return selected is not None and selected == question["correct_answer"]


def weight_of(question):
    return WEIGHTS[question["difficulty"]]


def weighted_score(questions, results):
    """Return (earned, maximum, percent). results is a list of booleans."""
    maximum = sum(weight_of(q) for q in questions)
    earned = sum(weight_of(q) for q, ok in zip(questions, results) if ok)
    percent = int(earned * 100 / maximum + 0.5) if maximum else 0  # round half up
    return earned, maximum, percent


def format_question(number, question):
    lines = [f"Question {number}: {question['question']}"]
    lines += [f"{label}) {question['options'][label]}" for label in LABELS]
    return "\n".join(lines)


def run_quiz(questions, input_fn=None, output_fn=print):
    input_fn = input if input_fn is None else input_fn
    output_fn("Welcome to the quiz!\n")
    results = []
    for number, question in enumerate(questions, start=1):
        output_fn(format_question(number, question))
        ok = is_correct(question, input_fn("Your answer: "))
        if ok:
            output_fn("Correct!\n")
        else:
            c = question["correct_answer"]
            output_fn(f"Not quite. The correct answer is {c}) {question['options'][c]}.\n")
        results.append(ok)
    earned, maximum, percent = weighted_score(questions, results)
    output_fn(f"You answered {sum(results)} out of {len(results)} correctly.")
    output_fn(f"Weighted score: {earned} out of {maximum} ({percent}%)")
    return results


def main(path=DEFAULT_PATH):
    try:
        questions = load_questions(path)
    except QuizDataError as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1
    run_quiz(questions)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else DEFAULT_PATH))
