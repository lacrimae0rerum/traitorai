"""Tests for the `shape` CLI command.

These tests focus on the output-directory guard: `shape` must never
overwrite the results of a previous run. If the requested output
directory already exists, the command must abort with a non-zero exit
code and a clear error message, leaving the existing contents untouched.
"""

from pathlib import Path

from click.testing import CliRunner

from traitor.cli.shape import shape


def _make_dummy_measurements_file(directory: Path) -> Path:
    """Create a file that satisfies the `-i` path validation (exists=True)."""
    measurements_file = directory / "measurements.csv"
    measurements_file.write_text("dummy\n")
    return measurements_file


def test_shape_aborts_when_output_directory_already_exists(tmp_path):
    """If the output directory exists, shape must abort without touching it."""
    runner = CliRunner()

    measurements_file = _make_dummy_measurements_file(tmp_path)

    existing_out_dir = tmp_path / "results"
    existing_out_dir.mkdir()
    previous_result = existing_out_dir / "pca.pkl"
    previous_result.write_text("previous run contents")

    result = runner.invoke(
        shape,
        ["-i", str(measurements_file), "-o", str(existing_out_dir)],
    )

    assert result.exit_code != 0
    assert "already exists" in result.output
    # The previous result must remain untouched (no silent overwrite).
    assert previous_result.exists()
    assert previous_result.read_text() == "previous run contents"


def test_shape_does_not_abort_on_mkdir_when_output_directory_is_new(tmp_path):
    """If the output directory does not exist, shape must not abort at mkdir.

    The command may still fail later because the dummy CSV is not a real
    measurements file, but it must NOT abort with the 'already exists'
    guard, and the output directory must have been created.
    """
    runner = CliRunner()

    measurements_file = _make_dummy_measurements_file(tmp_path)
    new_out_dir = tmp_path / "fresh_results"

    result = runner.invoke(
        shape,
        ["-i", str(measurements_file), "-o", str(new_out_dir)],
    )

    assert "already exists" not in result.output
    assert new_out_dir.exists()
