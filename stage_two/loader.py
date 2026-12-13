"""Load and validate quiz questions from a JSON file."""
import json

LABELS = ("A", "B", "C", "D")
DIFFICULTIES = ("easy", "medium", "hard")
MIN_QUESTIONS = 5


class QuizDataError(Exception):
    """Raised when the question file is missing, unreadable or invalid."""


def validate_question(q, index):
    where = f"Question {index + 1}"
    if not isinstance(q, dict):
        raise QuizDataError(f"{where}: must be an object")
    text = q.get("question")
    if not isinstance(text, str) or not text.strip():
        raise QuizDataError(f"{where}: missing question text")
    options = q.get("options")
    if not isinstance(options, dict) or sorted(options.keys()) != list(LABELS):
        raise QuizDataError(f"{where}: must have exactly four options labeled A, B, C, D")
    for label, value in options.items():
        if not isinstance(value, str) or not value.strip():
            raise QuizDataError(f"{where}: option {label} is empty")
    if "correct_answer" not in q:
        raise QuizDataError(f"{where}: missing correct_answer")
    if q["correct_answer"] not in LABELS:
        raise QuizDataError(f"{where}: correct_answer must be one of A, B, C, D")
    if "difficulty" not in q:
        raise QuizDataError(f"{where}: missing difficulty")
    if q["difficulty"] not in DIFFICULTIES:
        raise QuizDataError(f"{where}: difficulty must be easy, medium or hard")


def load_questions(path):
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except FileNotFoundError:
        raise QuizDataError(f"Question file not found: {path}")
    except OSError as e:
        raise QuizDataError(f"Cannot read question file {path}: {e}")
    except json.JSONDecodeError as e:
        raise QuizDataError(f"Invalid JSON in {path}: {e}")
    if not isinstance(data, dict) or not isinstance(data.get("questions"), list):
        raise QuizDataError("File must contain a 'questions' list")
    questions = data["questions"]
    if len(questions) < MIN_QUESTIONS:
        raise QuizDataError(f"Quiz needs at least {MIN_QUESTIONS} questions, found {len(questions)}")
    for i, q in enumerate(questions):
        validate_question(q, i)
    return questions
