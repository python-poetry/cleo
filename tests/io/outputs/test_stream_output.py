from __future__ import annotations

import os

from io import StringIO
from typing import TYPE_CHECKING

import pytest

from cleo.io.outputs.stream_output import StreamOutput


if TYPE_CHECKING:
    from pytest_mock import MockerFixture


@pytest.fixture()
def stream() -> StringIO:
    return StringIO()


@pytest.mark.parametrize(
    ["env", "is_decorated"],
    [
        ({"NO_COLOR": "1"}, False),
        ({"FORCE_COLOR": "1"}, True),
    ],
)
def test_is_decorated_respects_environment(
    stream: StringIO, environ: None, env: dict[str, str], is_decorated: bool
) -> None:
    os.environ.update(env)

    output = StreamOutput(stream)
    output.write_line("<fg=blue>FooBar</>")
    stream.seek(0)

    assert output.is_decorated() == is_decorated
    expected = "\x1b[34mFooBar\x1b[39m\n" if is_decorated else "FooBar\n"
    assert stream.read() == expected


@pytest.mark.parametrize(
    ["decorated", "has_color_support", "expected"],
    [
        (False, True, False),
        (True, False, True),
        (None, True, True),
        (None, False, False),
    ],
)
def test_is_decorated_explicit_value_overrides_color_support_detection(
    stream: StringIO,
    mocker: MockerFixture,
    decorated: bool | None,
    has_color_support: bool,
    expected: bool,
) -> None:
    mocker.patch.object(
        StreamOutput, "_has_color_support", return_value=has_color_support
    )

    output = StreamOutput(stream, decorated=decorated)

    assert output.is_decorated() is expected


@pytest.mark.parametrize(
    ["env", "decorated", "is_decorated"],
    [
        ({"FORCE_COLOR": "1"}, False, False),
        ({"FORCE_COLOR": "1"}, None, True),
        ({"FORCE_COLOR": "1"}, True, True),
        ({"NO_COLOR": "1"}, True, True),
    ],
)
def test_is_decorated_explicit_value_with_environment(
    stream: StringIO,
    mocker: MockerFixture,
    env: dict[str, str],
    decorated: bool | None,
    is_decorated: bool,
) -> None:
    mocker.patch.dict(os.environ, env, clear=True)

    output = StreamOutput(stream, decorated=decorated)
    output.write_line("<fg=blue>FooBar</>")

    assert output.is_decorated() is is_decorated
    expected = "\x1b[34mFooBar\x1b[39m\n" if is_decorated else "FooBar\n"
    assert stream.getvalue() == expected
