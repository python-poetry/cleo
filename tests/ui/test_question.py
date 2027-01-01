from __future__ import annotations

import os
import subprocess

from pathlib import Path
from typing import TYPE_CHECKING

import pytest

from cleo.ui.question import Question


if TYPE_CHECKING:
    from pytest_mock import MockerFixture

    from cleo.io.buffered_io import BufferedIO


def has_tty_available() -> bool:
    with Path(os.devnull).open("w", encoding="utf-8") as devnull:
        exit_code = subprocess.call(["stty", "2"], stdout=devnull, stderr=devnull)

    return exit_code == 0


TTY_AVAILABLE = has_tty_available()

# Not an `Exception`, so it ends the test instead of being retried by the question.
ASKED_AGAIN = pytest.fail.Exception("The question was asked again.")


def test_ask(io: BufferedIO) -> None:
    question = Question("What time is it?", "2PM")
    io.set_user_input("\n8AM\n")

    assert question.ask(io) == "2PM"

    io.clear_error()

    assert question.ask(io) == "8AM"
    assert io.fetch_error() == "What time is it? "


@pytest.mark.skipif(
    not TTY_AVAILABLE, reason="`stty` is required to test hidden response functionality"
)
def test_ask_hidden_response(io: BufferedIO) -> None:
    question = Question("What time is it?", "2PM")
    question.hide()
    io.set_user_input("8AM\n")

    assert question.ask(io) == "8AM"
    assert io.fetch_error() == "What time is it? "


def test_ask_and_validate(io: BufferedIO) -> None:
    error = "This is not a color!"

    def validator(color: str) -> str:
        if color not in ["white", "black"]:
            raise Exception(error)  # noqa: TRY002

        return color

    question = Question("What color was the white horse of Henry IV?", "white")
    question.set_validator(validator)
    question.set_max_attempts(2)

    io.set_user_input("\nblack\n")
    assert question.ask(io) == "white"
    assert question.ask(io) == "black"

    io.set_user_input("green\nyellow\norange\n")

    with pytest.raises(Exception) as e:
        question.ask(io)

    assert str(e.value) == error


@pytest.mark.parametrize("attempts", [None, 3])
def test_ask_aborts_at_end_of_input(
    io: BufferedIO, mocker: MockerFixture, attempts: int | None
) -> None:
    mocker.patch.object(io, "read_line", side_effect=["", ASKED_AGAIN])

    question = Question("What time is it?", "2PM")
    question.set_max_attempts(attempts)

    with pytest.raises(RuntimeError, match="Aborted"):
        question.ask(io)

    assert io.fetch_error() == "What time is it? "


def test_ask_aborts_at_end_of_input_after_invalid_answer(
    io: BufferedIO, mocker: MockerFixture
) -> None:
    mocker.patch.object(io, "read_line", side_effect=["soon\n", "", ASKED_AGAIN])

    question = Question("How many?")
    question.set_validator(int)

    with pytest.raises(RuntimeError, match="Aborted"):
        question.ask(io)

    assert io.fetch_error().count("How many? ") == 2


def test_ask_hidden_response_aborts_at_end_of_input(
    io: BufferedIO, mocker: MockerFixture
) -> None:
    mocker.patch("getpass.getpass", side_effect=[EOFError, ASKED_AGAIN])

    question = Question("What is the password?")
    question.hide()

    with pytest.raises(RuntimeError, match="Aborted"):
        question.ask(io)


def test_autocomplete_aborts_at_end_of_input(
    io: BufferedIO, mocker: MockerFixture
) -> None:
    mocker.patch.object(Question, "_has_stty_available", return_value=True)
    mocker.patch("subprocess.check_output", return_value=b"mode\n")
    restore_stty = mocker.patch("subprocess.call")
    mocker.patch.object(io, "read", side_effect=["", ASKED_AGAIN])

    question = Question("What color?")
    question.set_autocomplete_values(["white", "black"])

    with pytest.raises(RuntimeError, match="Aborted"):
        question.ask(io)

    restore_stty.assert_called_once_with(["stty", "mode"])


def test_no_interaction(io: BufferedIO) -> None:
    io.interactive(False)

    question = Question("Do you have a job?", "not yet")
    assert question.ask(io) == "not yet"


def test_ask_question_with_special_characters(io: BufferedIO) -> None:
    question = Question("What time is it, Sébastien?", "2PMë")
    io.set_user_input("\n")

    assert question.ask(io) == "2PMë"
    assert io.fetch_error() == "What time is it, Sébastien? "
