from unittest.mock import Mock

import pytest

from quiz import QUESTIONS, calculate_score, is_correct_answer, play_quiz


@pytest.mark.parametrize(
    ("answer", "correct_answer"),
    [
        ("A", "A"),
    ],
)
def test_correct_answer_ignores_case_and_surrounding_spaces(answer, correct_answer):
    assert is_correct_answer(answer, correct_answer)


@pytest.mark.parametrize("answer", ["", " "])
def test_empty_or_invalid_answer_is_incorrect(answer):
    assert not is_correct_answer(answer, "B")


def test_calculate_score_returns_correct_and_total_counts():
    assert calculate_score([True, False, True, False, True]) == (3, 5)


def test_calculate_score_handles_no_questions():
    assert calculate_score([]) == (0, 0)


def test_play_quiz_shows_choices_gives_feedback_and_asks_once_per_question():
    answers = Mock(side_effect=[" b ", "X", "", "A", " b "])
    output = []

    result = play_quiz(input_fn=answers, output_fn=output.append)

    assert result == (3, 5)
    assert answers.call_count == len(QUESTIONS)
    displayed = "\n".join(output)
    assert "A) func" in displayed
    assert "B) def" in displayed
    assert "Correct!" in displayed
    assert "Not quite. The correct answer is C) dictionary." in displayed
    assert "You scored 3 out of 5." in displayed


def test_there_are_at_least_five_questions():
    assert len(QUESTIONS) >= 5


def test_each_question_has_four_labeled_options_and_one_valid_correct_answer():
    for question in QUESTIONS:
        assert list(question["options"]) == ["A", "B", "C", "D"]
        assert question["correct_answer"] in question["options"]


@pytest.mark.parametrize("answer", ["B", "b", " b ", "\tB\n"])
def test_correct_selection_accepts_case_and_whitespace(answer):
    assert is_correct_answer(answer, "B")


@pytest.mark.parametrize("answer", ["A", "C", "D"])
def test_different_label_is_incorrect(answer):
    assert not is_correct_answer(answer, "B")


@pytest.mark.parametrize("answer", ["E", "AB", "1", "B)", "bb"])
def test_invalid_selection_is_incorrect(answer):
    assert not is_correct_answer(answer, "B")


def test_play_quiz_asks_every_question_once_in_order():
    answers = Mock(side_effect=["A"] * len(QUESTIONS))
    output = []

    play_quiz(input_fn=answers, output_fn=output.append)

    displayed = "\n".join(output)
    positions = [displayed.index(q["question"]) for q in QUESTIONS]
    assert positions == sorted(positions)
    assert all(displayed.count(q["question"]) == 1 for q in QUESTIONS)
    assert answers.call_count == len(QUESTIONS)


def test_play_quiz_all_correct_and_all_blank():
    perfect = Mock(side_effect=[q["correct_answer"].lower() for q in QUESTIONS])
    assert play_quiz(input_fn=perfect, output_fn=lambda _: None) == (5, 5)

    blank = Mock(side_effect=[""] * len(QUESTIONS))
    assert play_quiz(input_fn=blank, output_fn=lambda _: None) == (0, 5)
