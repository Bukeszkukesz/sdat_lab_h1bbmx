import random
import unittest
from unittest import mock

import quiz as game


def make_q(i, difficulty="easy", correct="B"):
    return {"question": f"Q{i}?", "options": {"A": "a", "B": "b", "C": "c", "D": "d"},
            "correct_answer": correct, "difficulty": difficulty}


def make_result(q, correct=True, elapsed=1.0, weight=1):
    return {"question": q, "correct": correct, "elapsed": elapsed, "weight": weight}


class FakeClock:
    """Each question: first call = start, second call = end (start + duration)."""
    def __init__(self, durations):
        self.times = []
        t = 0.0
        for d in durations:
            self.times += [t, t + d]
            t += d + 100
        self._it = iter(self.times)

    def __call__(self):
        return next(self._it)


def weights_for(qs):
    return {q["question"]: game.base_weight(q) for q in qs}


class OrderTests(unittest.TestCase):
    def test_each_question_once_and_shuffled(self):
        qs = [make_q(i) for i in range(8)]
        out = []
        with mock.patch("builtins.input", return_value="B"):
            results = game.play_round(qs, weights_for(qs), output_fn=out.append,
                                      clock=FakeClock([1] * 8), rng=random.Random(1))
        asked = [r["question"]["question"] for r in results]
        self.assertEqual(sorted(asked), sorted(q["question"] for q in qs))
        self.assertEqual(len(set(asked)), 8)

    def test_shuffle_changes_order_for_some_seed(self):
        qs = [make_q(i) for i in range(8)]
        orders = {tuple(q["question"] for q in game.shuffled(qs, random.Random(s))) for s in range(5)}
        self.assertGreater(len(orders), 1)
        self.assertEqual([q["question"] for q in qs], [f"Q{i}?" for i in range(8)])  # input untouched


class TimingTests(unittest.TestCase):
    def test_elapsed_recorded_for_correct_incorrect_and_invalid(self):
        qs = [make_q(i) for i in range(3)]
        # rng that keeps order
        class NoShuffle:
            def shuffle(self, x): pass
        with mock.patch("builtins.input", side_effect=["B", "A", ""]):
            results = game.play_round(qs, weights_for(qs), output_fn=lambda *_: None,
                                      clock=FakeClock([2.5, 4.0, 7.0]), rng=NoShuffle())
        self.assertEqual([r["elapsed"] for r in results], [2.5, 4.0, 7.0])
        self.assertEqual([r["correct"] for r in results], [True, False, False])


class AverageAndFastTests(unittest.TestCase):
    def test_average_includes_incorrect(self):
        qs = [make_q(i) for i in range(3)]
        results = [make_result(qs[0], True, 2), make_result(qs[1], False, 10), make_result(qs[2], True, 6)]
        self.assertAlmostEqual(game.average_time(results), 6.0)

    def test_fast_correct_strict_and_correct_only(self):
        qs = [make_q(i) for i in range(4)]
        results = [make_result(qs[0], True, 2),    # fast, correct -> yes
                   make_result(qs[1], False, 1),   # fast but wrong -> no
                   make_result(qs[2], True, 6),    # equals average -> no
                   make_result(qs[3], True, 15)]   # slow -> no
        self.assertAlmostEqual(game.average_time(results), 6.0)
        self.assertEqual(game.fast_correct(results), [qs[0]])


class PoolTests(unittest.TestCase):
    def results_for(self, qs, fast_idx):
        """Questions in fast_idx are correct and fast; others correct but slow."""
        return [make_result(q, True, 1.0 if i in fast_idx else 9.0) for i, q in enumerate(qs)]

    def test_removes_eligible_when_five_remain(self):
        qs = [make_q(i) for i in range(7)]
        pool = game.next_pool(qs, self.results_for(qs, {0, 1}))
        self.assertEqual(len(pool), 5)
        self.assertNotIn(qs[0], pool)
        self.assertNotIn(qs[1], pool)

    def test_exactly_five_after_removal_is_allowed(self):
        qs = [make_q(i) for i in range(6)]
        pool = game.next_pool(qs, self.results_for(qs, {0}))
        self.assertEqual(len(pool), 5)

    def test_keeps_questions_when_fewer_than_five_would_remain(self):
        qs = [make_q(i) for i in range(6)]
        pool = game.next_pool(qs, self.results_for(qs, {0, 1, 2}))
        self.assertEqual(len(pool), 5)  # only one could be removed

    def test_five_question_pool_never_shrinks(self):
        qs = [make_q(i) for i in range(5)]
        pool = game.next_pool(qs, self.results_for(qs, {0, 1}))
        self.assertEqual(pool, qs)

    def test_pool_without_eligible_unchanged(self):
        qs = [make_q(i) for i in range(8)]
        results = [make_result(q, False, 3.0) for q in qs]
        self.assertEqual(game.next_pool(qs, results), qs)


class WeightTests(unittest.TestCase):
    def setUp(self):
        self.qs = [make_q(0, "easy"), make_q(1, "medium"), make_q(2, "hard"),
                   make_q(3, "easy"), make_q(4, "medium")]

    def test_missed_increases_by_one(self):
        results = [make_result(self.qs[0], False, 1)]
        self.assertEqual(game.next_weights([self.qs[0]], results)["Q0?"], 2)

    def test_slow_correct_increases_by_one_at_threshold(self):
        results = [make_result(self.qs[1], True, 10.0), make_result(self.qs[2], True, 9.99)]
        w = game.next_weights([self.qs[1], self.qs[2]], results)
        self.assertEqual(w["Q1?"], 3)
        self.assertEqual(w["Q2?"], 3)   # unchanged hard weight

    def test_missed_and_slow_still_only_one(self):
        results = [make_result(self.qs[2], False, 30)]
        self.assertEqual(game.next_weights([self.qs[2]], results)["Q2?"], 4)

    def test_weight_does_not_accumulate_across_rounds(self):
        # previous round weight was already raised, but base is used + 1 only
        results = [make_result(self.qs[0], False, 1, weight=2)]
        self.assertEqual(game.next_weights([self.qs[0]], results)["Q0?"], 2)
        results = [make_result(self.qs[0], True, 1, weight=2)]
        self.assertEqual(game.next_weights([self.qs[0]], results)["Q0?"], 1)


class RoundScoreTests(unittest.TestCase):
    def test_uses_round_weights(self):
        qs = [make_q(i) for i in range(3)]
        results = [make_result(qs[0], True, 1, 3), make_result(qs[1], False, 1, 2),
                   make_result(qs[2], True, 1, 1)]
        self.assertEqual(game.round_score(results), (2, 3, 4, 6, 67))


class ReplayFlowTests(unittest.TestCase):
    def play(self, answers, durations, n=7):
        qs = [make_q(i) for i in range(n)]
        out = []
        with mock.patch("builtins.input", side_effect=answers):
            rounds = game.run_game(qs, output_fn=out.append, clock=FakeClock(durations),
                                   rng=random.Random(0))
        return qs, rounds, "\n".join(out)

    def test_decline_finishes_after_one_round(self):
        _, rounds, text = self.play(["B"] * 7 + ["n"], [1] * 7)
        self.assertEqual(len(rounds), 1)
        self.assertIn("Weighted score: 7 out of 7 (100%)", text)
        self.assertIn("7 out of 7 correctly", text)

    def test_replay_uses_updated_pool_and_weights(self):
        # round 1: all correct; first two answered fast (1s), rest slow (10s) -> avg 7.43
        # fast+correct = first two asked -> removed (7 -> 5)
        # slow ones (>=10s) get weight +1
        durations = [1, 1, 10, 10, 10, 10, 10] + [1] * 5
        qs, rounds, text = self.play(["B"] * 7 + ["y"] + ["B"] * 5 + ["no"], durations)
        self.assertEqual(len(rounds), 2)
        self.assertEqual(len(rounds[0]), 7)
        self.assertEqual(len(rounds[1]), 5)
        removed = {r["question"]["question"] for r in rounds[0][:2]}
        round2_questions = {r["question"]["question"] for r in rounds[1]}
        self.assertTrue(removed.isdisjoint(round2_questions))
        for r in rounds[1]:
            self.assertEqual(r["weight"], 2)   # easy (1) + slow-last-round
        self.assertIn("--- Round 2 ---", text)
        self.assertIn("Weighted score: 10 out of 10 (100%)", text)

    def test_retired_questions_do_not_return(self):
        durations = [1, 1, 10, 10, 10, 10, 10] + [5] * 5 + [5] * 5
        _, rounds, _ = self.play(["B"] * 7 + ["y"] + ["B"] * 5 + ["y"] + ["B"] * 5 + ["n"], durations)
        self.assertEqual(len(rounds), 3)
        self.assertEqual(len(rounds[2]), 5)


if __name__ == "__main__":
    unittest.main()
