# NOTE: these tests reference line numbers from code in this file,
# so it's sensitive to refactoring
from __future__ import annotations

import re

import pytest

from cleo.io.buffered_io import BufferedIO
from cleo.io.outputs.output import Verbosity
from cleo.ui.exception_trace.component import ExceptionTrace
from tests.fixtures.exceptions import nested1
from tests.fixtures.exceptions import nested2
from tests.fixtures.exceptions import raiser_with_suppressed_context
from tests.fixtures.exceptions import recursion
from tests.fixtures.exceptions import simple


def test_render_better_error_message() -> None:
    io = BufferedIO()

    try:
        simple.simple_exception()
    except Exception as e:
        trace = ExceptionTrace(e)

    trace.render(io)

    expected = f"""\

  Exception

  Failed

  at {trace._get_relative_file_path(simple.__file__)}:2 in simple_exception
        1│ def simple_exception() -> None:
    →   2│     raise Exception("Failed")
        3│ 
"""
    assert expected == io.fetch_output()


def test_render_debug_better_error_message() -> None:
    io = BufferedIO()
    io.set_verbosity(Verbosity.DEBUG)

    try:
        simple.simple_exception()
    except Exception as e:  # Exception
        trace = ExceptionTrace(e)

    trace.render(io)

    lineno = 48
    expected = f"""
  Stack trace:

  1  {trace._get_relative_file_path(__file__)}:{lineno} in \
test_render_debug_better_error_message
       {lineno - 2}│ 
       {lineno - 1}│     try:
    →  {lineno + 0}│         simple.simple_exception()
       {lineno + 1}│     except Exception as e:  # Exception
       {lineno + 2}│         trace = ExceptionTrace(e)

  Exception

  Failed

  at {trace._get_relative_file_path(simple.__file__)}:2 in simple_exception
        1│ def simple_exception() -> None:
    →   2│     raise Exception("Failed")
        3│ 
"""

    assert io.fetch_output() == expected


def test_render_debug_better_error_message_recursion_error() -> None:
    io = BufferedIO()
    io.set_verbosity(Verbosity.DEBUG)

    try:
        recursion.recursion_error()
    except RecursionError as e:
        trace = ExceptionTrace(e)

    lineno = 84
    trace.render(io)

    expected = rf"""^
  Stack trace:

  \d+  {re.escape(str(trace._get_relative_file_path(__file__)))}:{lineno} in test_render_debug_better_error_message_recursion_error
         {lineno - 2}\│ 
         {lineno - 1}\│     try:
      →  {lineno + 0}\│         recursion.recursion_error\(\)
         {lineno + 1}\│     except RecursionError as e:
         {lineno + 2}\│         trace = ExceptionTrace\(e\)

  ...  Previous frame repeated \d+ times

  \s*\d+  {re.escape(str(trace._get_relative_file_path(recursion.__file__)))}:2 in recursion_error
          1\│ def recursion_error\(\) -> None:
      →   2\│     recursion_error\(\)
          3\│ 

  RecursionError

  maximum recursion depth exceeded

  at {re.escape(str(trace._get_relative_file_path(recursion.__file__)))}:2 in recursion_error
        1\│ def recursion_error\(\) -> None:
    →   2\│     recursion_error\(\)
        3\│ 
"""

    assert re.match(expected, io.fetch_output()) is not None


def test_render_very_verbose_better_error_message() -> None:
    io = BufferedIO()
    io.set_verbosity(Verbosity.VERY_VERBOSE)

    try:
        simple.simple_exception()
    except Exception as e:  # Exception
        trace = ExceptionTrace(e)

    trace.render(io)

    expected = f"""
  Stack trace:

  1  {trace._get_relative_file_path(__file__)}:126 in \
test_render_very_verbose_better_error_message
       simple.simple_exception()

  Exception

  Failed

  at {trace._get_relative_file_path(simple.__file__)}:2 in simple_exception
        1│ def simple_exception() -> None:
    →   2│     raise Exception("Failed")
        3│ 
"""

    assert expected == io.fetch_output()


def test_render_debug_better_error_message_recursion_error_with_multiple_duplicated_frames() -> (
    None
):
    def first() -> None:
        def second() -> None:
            first()

        second()

    io = BufferedIO()
    io.set_verbosity(Verbosity.VERY_VERBOSE)

    with pytest.raises(RecursionError) as e:
        first()

    trace = ExceptionTrace(e.value)

    trace.render(io)

    expected = r"...  Previous 2 frames repeated \d+ times"

    assert re.search(expected, io.fetch_output()) is not None


def test_render_can_ignore_given_files() -> None:
    io = BufferedIO()
    io.set_verbosity(Verbosity.VERY_VERBOSE)

    with pytest.raises(Exception) as e:
        nested2.call()

    trace = ExceptionTrace(e.value)
    trace.ignore_files_in(rf"^{re.escape(nested1.__file__)}$")
    trace.render(io)

    lineno = 181
    expected = f"""
  Stack trace:

  2  {trace._get_relative_file_path(__file__)}:{lineno} in \
test_render_can_ignore_given_files
       nested2.call()

  1  {trace._get_relative_file_path(nested2.__file__)}:8 in call
       run()

  Exception

  Foo

  at {trace._get_relative_file_path(nested1.__file__)}:3 in inner
        1│ def outer() -> None:
        2│     def inner() -> None:
    →   3│         raise Exception("Foo")
        4│ 
        5│     inner()
        6│ 
"""

    assert io.fetch_output() == expected


def test_render_shows_ignored_files_if_in_debug_mode() -> None:
    io = BufferedIO()
    io.set_verbosity(Verbosity.DEBUG)

    with pytest.raises(Exception) as e:
        nested2.call()

    trace = ExceptionTrace(e.value)
    trace.ignore_files_in(rf"^{re.escape(nested1.__file__)}$")

    trace.render(io)
    lineno = 219
    expected = f"""
  Stack trace:

  4  {trace._get_relative_file_path(__file__)}:{lineno} in \
test_render_shows_ignored_files_if_in_debug_mode
      {lineno - 2}│ 
      {lineno - 1}│     with pytest.raises(Exception) as e:
    → {lineno + 0}│         nested2.call()
      {lineno + 1}│ 
      {lineno + 2}│     trace = ExceptionTrace(e.value)

  3  {trace._get_relative_file_path(nested2.__file__)}:8 in call
        6│         outer()
        7│ 
    →   8│     run()
        9│ 

  2  {trace._get_relative_file_path(nested2.__file__)}:6 in run
        4│ def call() -> None:
        5│     def run() -> None:
    →   6│         outer()
        7│ 
        8│     run()

  1  {trace._get_relative_file_path(nested1.__file__)}:5 in outer
        3│         raise Exception("Foo")
        4│ 
    →   5│     inner()
        6│ 

  Exception

  Foo

  at {trace._get_relative_file_path(nested1.__file__)}:3 in inner
        1│ def outer() -> None:
        2│     def inner() -> None:
    →   3│         raise Exception("Foo")
        4│ 
        5│     inner()
        6│ 
"""

    assert io.fetch_output() == expected


def test_render_falls_back_on_ascii_symbols() -> None:
    io = BufferedIO(supports_utf8=False)

    with pytest.raises(Exception) as e:
        simple.simple_exception()

    trace = ExceptionTrace(e.value)

    trace.render(io)

    expected = f"""
  Exception

  Failed

  at {trace._get_relative_file_path(simple.__file__)}:2 in simple_exception
        1| def simple_exception() -> None:
    >   2|     raise Exception("Failed")
        3| 
"""

    assert io.fetch_output() == expected


def test_empty_source_file_do_not_break_highlighter() -> None:
    from cleo.ui.exception_trace.component import Highlighter

    highlighter = Highlighter()
    highlighter.highlighted_lines("")


def test_docstrings_are_correctly_rendered() -> None:
    from cleo.formatters.formatter import Formatter
    from cleo.ui.exception_trace.component import Highlighter

    source = '''
def test():
    """
    Doctring
    """
    ...
'''

    formatter = Formatter()
    highlighter = Highlighter()
    lines = highlighter.highlighted_lines(source)

    assert [formatter.format(line) for line in lines] == [*source.splitlines(), ""]


def test_simple_render() -> None:
    io = BufferedIO()

    with pytest.raises(Exception) as e:
        simple.simple_exception()

    trace = ExceptionTrace(e.value)

    trace.render(io, simple=True)

    expected = """
Failed
"""

    assert io.fetch_output() == expected


def test_simple_render_aborts_if_no_message() -> None:
    io = BufferedIO()

    with pytest.raises(Exception) as e:
        raise AssertionError

    trace = ExceptionTrace(e.value)

    trace.render(io, simple=True)
    lineno = 343

    expected = f"""
  AssertionError

  

  at {trace._get_relative_file_path(__file__)}:{lineno} in \
test_simple_render_aborts_if_no_message
      {lineno - 4}│ def test_simple_render_aborts_if_no_message() -> None:
      {lineno - 3}│     io = BufferedIO()
      {lineno - 2}│ 
      {lineno - 1}│     with pytest.raises(Exception) as e:
    → {lineno + 0}│         raise AssertionError
      {lineno + 1}│ 
      {lineno + 2}│     trace = ExceptionTrace(e.value)
      {lineno + 3}│ 
      {lineno + 4}│     trace.render(io, simple=True)
"""
    assert expected == io.fetch_output()


def test_render_with_suppressed_context() -> None:
    io = BufferedIO()
    lineno = 6

    # Arrange: Trigger and catch the exception
    with pytest.raises(RuntimeError) as excinfo:
        raiser_with_suppressed_context.raiser_with_suppressed_context()

    trace = ExceptionTrace(excinfo.value)

    trace.render(io)

    expected = f"""\

  RuntimeError

  This error should be displayed.

  at {trace._get_relative_file_path(raiser_with_suppressed_context.__file__)}:{lineno} in raiser_with_suppressed_context
        {lineno - 4}│ def raiser_with_suppressed_context() -> None:
        {lineno - 3}│     try:
        {lineno - 2}│         raise ValueError("This error should be suppressed.")
        {lineno - 1}│     except ValueError:
    →   {lineno + 0}│         raise RuntimeError("This error should be displayed.") from None
        {lineno + 1}│ 
"""
    assert expected == io.fetch_output()


def test_render_with_explicit_cause() -> None:
    io = BufferedIO()

    try:
        try:
            raise ValueError("Root cause error.")
        except ValueError as cause:
            raise RuntimeError("Outer wrapper error.") from cause
    except RuntimeError as exc:
        ExceptionTrace(exc).render(io)

    output = io.fetch_output()
    assert "\n  ValueError\n\n  Root cause error.\n" in output
    assert "The following error occurred when trying to handle this error:" in output
    assert "\n  RuntimeError\n\n  Outer wrapper error.\n" in output
    assert output.index("\n  ValueError\n\n  Root cause error.\n") < output.index(
        "\n  RuntimeError\n\n  Outer wrapper error.\n"
    )


def test_render_with_unraised_explicit_cause_omits_dangling_header() -> None:
    io = BufferedIO()

    try:
        raise RuntimeError("Outer wrapper error.") from ValueError("Never raised.")
    except RuntimeError as exc:
        ExceptionTrace(exc).render(io)

    output = io.fetch_output()
    assert "\n  RuntimeError\n\n  Outer wrapper error.\n" in output
    assert (
        "The following error occurred when trying to handle this error:" not in output
    )


def test_render_with_cyclic_cause_does_not_recurse() -> None:
    io = BufferedIO()

    try:
        try:
            raise ValueError("Self-referencing error.")
        except ValueError as cause:
            raise cause from cause
    except ValueError as exc:
        ExceptionTrace(exc).render(io)

    output = io.fetch_output()
    assert output.count("\n  ValueError\n\n  Self-referencing error.\n") == 1
    assert (
        "The following error occurred when trying to handle this error:" not in output
    )


def test_render_traverses_past_unraised_intermediate_cause() -> None:
    io = BufferedIO()

    try:
        try:
            raise ValueError("Root cause error.")
        except ValueError as root:
            middle = TypeError("Unraised middle error.")
            middle.__cause__ = root
            raise RuntimeError("Outer wrapper error.") from middle
    except RuntimeError as exc:
        ExceptionTrace(exc).render(io)

    output = io.fetch_output()
    assert "\n  ValueError\n\n  Root cause error.\n" in output
    assert "\n  TypeError\n\n  Unraised middle error.\n" not in output
    assert (
        output.count("The following error occurred when trying to handle this error:")
        == 1
    )
    assert "\n  RuntimeError\n\n  Outer wrapper error.\n" in output
    assert output.index("\n  ValueError\n\n  Root cause error.\n") < output.index(
        "\n  RuntimeError\n\n  Outer wrapper error.\n"
    )


def test_render_deep_exception_chain_does_not_hit_recursion_limit() -> None:
    import sys

    depth = sys.getrecursionlimit() + 50
    try:
        raise ValueError("Deep root error.")
    except ValueError as root:
        chain: BaseException = root
        for i in range(depth):
            nxt = RuntimeError(f"Link {i}").with_traceback(root.__traceback__)
            nxt.__cause__ = chain
            chain = nxt
        try:
            raise RuntimeError("Deep outer error.") from chain
        except RuntimeError as outer:
            io = BufferedIO()
            ExceptionTrace(outer).render(io)

    output = io.fetch_output()
    assert "\n  ValueError\n\n  Deep root error.\n" in output
    assert "\n  RuntimeError\n\n  Deep outer error.\n" in output
    assert (
        output.count("The following error occurred when trying to handle this error:")
        == depth + 1
    )
    assert output.index("\n  ValueError\n\n  Deep root error.\n") < output.index(
        "\n  RuntimeError\n\n  Deep outer error.\n"
    )
