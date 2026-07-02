"""Tests for background-color parsing in the `extract` pipeline.

`run_single` parses the `--background_color` option before touching any
image. These tests pin the observable contract of that parsing:

- A malformed color aborts the command with exit code 1 and a clear error
  message (both the "r,g,b" and the "#hex" branches).
- A well-formed color ("255,0,0" or "#ff0000") gets PAST parsing without
  aborting. It fails later because the image file does not exist, but that
  failure is NOT the parse-time SystemExit.

These guard against the previous bare `except:` clauses, which swallowed
everything (including KeyboardInterrupt/SystemExit) and could mask bugs.
"""

import pytest

from traitor.cli.extract import run_single


def _run_single_with_color(image_file, out_dir, background_color):
    """Invoke run_single supplying harmless defaults for the flags."""
    return run_single(
        image_file,
        out_dir,
        background_color,
        False,  # masks_output
        False,  # bbox_output
        False,  # contour_output
        0,  # padding
        False,  # rm_bg
        False,  # adaptive
    )


def test_invalid_rgb_color_aborts_with_exit_code_1(tmp_path, capsys):
    with pytest.raises(SystemExit) as exc_info:
        _run_single_with_color(tmp_path / "missing.png", tmp_path, "255,0,x")

    assert exc_info.value.code == 1
    assert "could not parse background_color" in capsys.readouterr().err


def test_invalid_hex_color_aborts_with_exit_code_1(tmp_path, capsys):
    with pytest.raises(SystemExit) as exc_info:
        _run_single_with_color(tmp_path / "missing.png", tmp_path, "#gg0000")

    assert exc_info.value.code == 1
    assert "could not parse background_color" in capsys.readouterr().err


def test_out_of_range_rgb_color_aborts_with_exit_code_1(tmp_path, capsys):
    with pytest.raises(SystemExit) as exc_info:
        _run_single_with_color(tmp_path / "missing.png", tmp_path, "300,0,0")

    assert exc_info.value.code == 1
    assert "range 0..255" in capsys.readouterr().err


def test_valid_rgb_color_passes_parsing(tmp_path):
    # "255,0,0" is valid: parsing must succeed and the command must proceed
    # past the parse step, failing only later when it cannot read the image.
    with pytest.raises(Exception) as exc_info:
        _run_single_with_color(tmp_path / "missing.png", tmp_path, "255,0,0")

    assert not isinstance(exc_info.value, SystemExit)


def test_valid_hex_color_passes_parsing(tmp_path):
    # "#ff0000" is valid: same expectation as the RGB case above.
    with pytest.raises(Exception) as exc_info:
        _run_single_with_color(tmp_path / "missing.png", tmp_path, "#ff0000")

    assert not isinstance(exc_info.value, SystemExit)
