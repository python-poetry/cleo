from __future__ import annotations

import pytest

from cleo.io.outputs.buffered_output import BufferedOutput


@pytest.mark.parametrize("reset", ["fetch", "clear"])
def test_existing_section_writes_to_buffer_after_reset(
    reset: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("NO_COLOR", "1")
    output = BufferedOutput()
    section = output.section()
    section.write_line("before")

    if reset == "fetch":
        assert output.fetch() == "before\n"
    else:
        output.clear()

    output.write_line("parent")
    section.write_line("after")

    assert output.fetch() == "parent\nafter\n"
