"""Stage 3: multi-round quiz engine with timing, retirement and adaptive weights."""
import math
import os
import random
import sys
import time

from loader import LABELS, QuizDataError, load_questions

BASE_WEIGHTS = {"easy": 1, "medium": 2, "hard": 3}
MIN_POOL = 5
SLOW_SECONDS = 10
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


def base_weight(question):
    return BASE_WEIGHTS[question["difficulty"]]


def shuffled(questions, rng=random):
    order = list(questions)
    rng.shuffle(order)
    return order


def format_question(number, question):
    lines = [f"Question {number}: {question['question']}"]
    lines += [f"{label}) {question['options'][label]}" for label in LABELS]
    return "\n".join(lines)


def play_round(questions, weights, input_fn=None, output_fn=print,
               clock=time.monotonic, rng=random):
    """Play one round. weights maps question text -> weight for this round.

    Returns a list of result dicts in the order asked.
    """
    input_fn = input if input_fn is None else input_fn
    results = []
    for number, question in enumerate(shuffled(questions, rng), start=1):
        output_fn(format_question(number, question))
        start = clock()
        raw = input_fn("Your answer: ")
        elapsed = clock() - start
        ok = is_correct(question, raw)
        if ok:
            output_fn("Correct!\n")
        else:
            c = question["correct_answer"]
            output_fn(f"Not quite. The correct answer is {c}) {question['options'][c]}.\n")
        results.append({"question": question, "correct": ok, "elapsed": elapsed,
                        "weight": weights[question["question"]]})
    return results


def round_score(results):
    """Return (correct_count, total, earned, maximum, percent)."""
    maximum = sum(r["weight"] for r in results)
    earned = sum(r["weight"] for r in results if r["correct"])
    percent = int(earned * 100 / maximum + 0.5) if maximum else 0
    return sum(1 for r in results if r["correct"]), len(results), earned, maximum, percent


def average_time(results):
    return sum(r["elapsed"] for r in results) / len(results) if results else 0.0


def fast_correct(results):
    """Questions answered correctly and strictly faster than the round average."""
    avg = average_time(results)
    return [r["question"] for r in results if r["correct"] and r["elapsed"] < avg]


def next_pool(pool, results):
    """Remove eligible questions, never leaving fewer than MIN_POOL."""
    eligible = {q["question"] for q in fast_correct(results)}
    fastest_first = sorted((r for r in results if r["question"]["question"] in eligible),
                           key=lambda r: r["elapsed"])
    remaining = list(pool)
    for r in fastest_first:
        if len(remaining) - 1 >= MIN_POOL:
            remaining.remove(r["question"])
    return remaining


def next_weights(pool, results):
    """Weights for the next round, from the immediately previous round only."""
    previous = {r["question"]["question"]: r for r in results}
    weights = {}
    for q in pool:
        weight = base_weight(q)
        r = previous.get(q["question"])
        if r is not None and (not r["correct"] or r["elapsed"] >= SLOW_SECONDS):
            weight += 1
        weights[q["question"]] = weight
    return weights


def wants_to_play_again(raw):
    return raw is not None and raw.strip().lower() in ("y", "yes")


def run_game(questions, input_fn=None, output_fn=print, clock=time.monotonic, rng=random):
    input_fn = input if input_fn is None else input_fn
    output_fn("Welcome to the quiz!\n")
    pool = list(questions)
    weights = {q["question"]: base_weight(q) for q in pool}
    all_rounds = []
    round_number = 1
    while True:
        output_fn(f"--- Round {round_number} ---\n")
        results = play_round(pool, weights, input_fn, output_fn, clock, rng)
        all_rounds.append(results)
        correct, total, earned, maximum, percent = round_score(results)
        output_fn(f"You answered {correct} out of {total} correctly.")
        output_fn(f"Weighted score: {earned} out of {maximum} ({percent}%)")
        output_fn(f"Average response time: {average_time(results):.1f}s\n")
        if not wants_to_play_again(input_fn("Play again? (y/n): ")):
            break
        pool_after = next_pool(pool, results)
        weights = next_weights(pool_after, results)
        pool = pool_after
        round_number += 1
    output_fn("Thanks for playing!")
    return all_rounds


def main(path=DEFAULT_PATH):
    try:
        questions = load_questions(path)
    except QuizDataError as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1
    run_game(questions)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else DEFAULT_PATH))
