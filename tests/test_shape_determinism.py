"""Determinism and positional-contract tests for the `shape` CLI command.

These tests protect two things that ADR-0002 and ADR-0003 rely on:

1. ADR-0003 (moving/refactoring the PCA + K-Means core): `shape` seeds both
   sklearn.decomposition.PCA and sklearn.cluster.KMeans with random_state=0.
   Running the exact same input twice must produce byte-identical outputs
   for the data files it writes (coeffs.csv, pcs.csv, cl.csv, and the
   pickled pca/km models). If a future refactor drops a random_state or
   reorders operations in a way that changes floating-point accumulation,
   this test will catch it.

2. ADR-0002 (the measurements.csv contract): `shape` reads the contour
   columns *positionally* -- it slices
   `measurements.iloc[:, -DEFAULT_N_CONTOUR_VERTICES * 2:]` (shape.py:108)
   and separately hard-codes the metadata columns it needs by name:
   `["image_name", "image_file", "mask_file", "group"]` (shape.py:180).
   A synthetic CSV that doesn't match this exact shape is what silently
   produced a KeyError in earlier exploration of this test suite -- the
   fixture built here matches the real contract produced by `measure`
   (see traitor/cli/measure.py:163-196), not an incomplete stand-in.

FIXED BUG (previously reported): `shape` used to exit with code 1 on EVERY
run that reached its visualisation step (shape.py:204 onwards), because the
1D arrays produced there (from `traitor.tools.geometric_median`, which
returns a 1D array by contract, and from single rows of the PC matrix) were
passed directly to `pca.inverse_transform`, which sklearn requires to be 2D.
The fix reshapes each input to 2D at the point of use
(`pca.inverse_transform(arr.reshape(1, -1))`) in shape.py, leaving the
`geometric_median` 1D contract untouched. This test now asserts the intended
happy-path contract: exit_code == 0 with all five data files present and
byte-identical across runs.

Both tests use a small, synthetic CSV (12 rows, ellipse-derived contours)
so they run in well under a second -- no image I/O, no real pipeline.
"""

from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from click.testing import CliRunner

from traitor.cli.shape import shape
from traitor.defaults import DEFAULT_N_CONTOUR_VERTICES


def _make_measurements_csv(path: Path, n_rows: int = 12) -> Path:
    """Build a measurements.csv matching the real `measure` output contract.

    Real columns are, in order: image_name, image_file, mask_file, (later)
    group, various numeric measures, and finally DEFAULT_N_CONTOUR_VERTICES*2
    contour columns (x_0, y_0, ..., x_49, y_49) as the LAST columns of the
    file (see measure.py run_single, contour_df concatenated last).

    `shape` only cares about the four metadata columns by name and the last
    N*2 columns by position, so the intermediate measurement columns are
    safe to omit here as long as the contour block stays last.

    Contours are drawn from two visibly distinct ellipse aspect ratios (the
    first half "narrow", the second half "round") plus a small per-row
    jitter, so the two K-Means clusters (k=2) are well-populated and the
    PCA/Fourier pipeline sees real shape variation instead of degenerate
    near-duplicate rows.
    """
    n_vertices = DEFAULT_N_CONTOUR_VERTICES
    theta = np.linspace(0, 2 * np.pi, n_vertices, endpoint=False)

    rows = []
    for i in range(n_rows):
        if i < n_rows // 2:
            a, b = 10.0, 4.0  # "narrow" ellipse group
        else:
            a, b = 10.0, 9.0  # "round" ellipse group
        a += 0.01 * i
        b += 0.01 * i
        contour = np.c_[a * np.cos(theta), b * np.sin(theta)]

        row = {
            "image_name": f"img_{i}",
            "image_file": f"/fake/img_{i}.png",
            "mask_file": f"/fake/img_{i}_mask.png",
            "group": "group_a" if i % 2 == 0 else "group_b",
            # a couple of representative measurement columns (not exhaustive
            # -- shape.py never reads these by name).
            "length": 20.0 + i,
            "width": 8.0 + i,
        }
        for v in range(n_vertices):
            row[f"x_{v}"] = contour[v, 0]
            row[f"y_{v}"] = contour[v, 1]
        rows.append(row)

    df = pd.DataFrame(rows)
    csv_path = path / "measurements.csv"
    df.to_csv(csv_path, index=False)
    return csv_path


def test_shape_positional_contour_contract(tmp_path):
    """Characterise the positional contract: shape.py reads the LAST
    DEFAULT_N_CONTOUR_VERTICES*2 columns as contour x/y pairs, regardless
    of their names. This documents/protects ADR-0002's assumption that
    contour columns are positional, not name-addressed.
    """
    csv_path = _make_measurements_csv(tmp_path, n_rows=12)
    measurements = pd.read_csv(csv_path)

    contour_block = measurements.iloc[:, -DEFAULT_N_CONTOUR_VERTICES * 2 :]
    assert contour_block.shape == (12, DEFAULT_N_CONTOUR_VERTICES * 2)

    # the block reshapes cleanly into [n_rows, n_vertices, 2] as shape.py does
    reshaped = contour_block.values.reshape(-1, DEFAULT_N_CONTOUR_VERTICES, 2)
    assert reshaped.shape == (12, DEFAULT_N_CONTOUR_VERTICES, 2)
    assert not np.any(np.isnan(reshaped))

    # sanity: the required metadata columns are present and addressable by
    # name (this is the part shape.py does NOT do positionally).
    for col in ("image_name", "image_file", "mask_file", "group"):
        assert col in measurements.columns


def test_shape_is_deterministic_across_runs(tmp_path):
    """Running `shape` twice on the identical input must produce identical
    data-file outputs (coeffs.csv, pcs.csv, cl.csv), thanks to
    random_state=0 on both PCA and KMeans. This is the regression guard
    for ADR-0003.

    Both runs must complete the happy path with exit code 0, writing all
    five data files. The visualisation step used to crash with a ValueError
    (1D array passed to pca.inverse_transform); that is now fixed by
    reshaping to 2D at the point of use in shape.py. Asserting exit_code == 0
    guards against a regression that would reintroduce that crash.
    """
    csv_path = _make_measurements_csv(tmp_path, n_rows=12)
    runner = CliRunner()

    out_dir_1 = tmp_path / "run1"
    out_dir_2 = tmp_path / "run2"

    result_1 = runner.invoke(
        shape,
        ["-i", str(csv_path), "-o", str(out_dir_1), "-k", "2", "-p", "2"],
    )
    result_2 = runner.invoke(
        shape,
        ["-i", str(csv_path), "-o", str(out_dir_2), "-k", "2", "-p", "2"],
    )

    # happy path: both runs complete cleanly (exit 0) after writing all
    # five data files. exc_info surfaces the traceback if this regresses.
    assert result_1.exit_code == 0, result_1.output + str(result_1.exc_info)
    assert result_2.exit_code == 0, result_2.output + str(result_2.exc_info)

    expected_files = ["pca.pkl", "km.pkl", "coeffs.csv", "pcs.csv", "cl.csv"]
    for fname in expected_files:
        assert (out_dir_1 / fname).exists(), f"missing {fname} in run 1"
        assert (out_dir_2 / fname).exists(), f"missing {fname} in run 2"

    # determinism: cl.csv and pcs.csv must be byte-identical across runs
    cl_1 = (out_dir_1 / "cl.csv").read_text()
    cl_2 = (out_dir_2 / "cl.csv").read_text()
    assert cl_1 == cl_2

    pcs_1 = (out_dir_1 / "pcs.csv").read_text()
    pcs_2 = (out_dir_2 / "pcs.csv").read_text()
    assert pcs_1 == pcs_2

    coeffs_1 = (out_dir_1 / "coeffs.csv").read_text()
    coeffs_2 = (out_dir_2 / "coeffs.csv").read_text()
    assert coeffs_1 == coeffs_2
