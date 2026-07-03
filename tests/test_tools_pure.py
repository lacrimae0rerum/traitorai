"""Characterisation tests for the pure geometric helpers in `traitor.tools`.

These functions are the core that ADR-0003/ADR-0004 plan to move/refactor.
They are pure (no image I/O, no filesystem access) and fast, so they are
tested directly with small synthetic numpy arrays rather than real images.

Scope: `polygon_area`, `resample_polygon`, `reset_starting_point`,
`geometric_median`, `get_contours`. Every test here must run in well under
a second; there is no image loading anywhere in this file.
"""

import numpy as np
import pytest

from traitor.tools import (
    polygon_area,
    resample_polygon,
    reset_starting_point,
    geometric_median,
    get_contours,
)


# ---------------------------------------------------------------------------
# polygon_area
# ---------------------------------------------------------------------------


def test_polygon_area_unit_square():
    """A 1x1 axis-aligned square has area 1, regardless of winding order."""
    square = np.array([[0, 0], [1, 0], [1, 1], [0, 1]], dtype=float)
    assert polygon_area(square) == pytest.approx(1.0)


def test_polygon_area_right_triangle():
    """A right triangle with legs 3 and 4 has area 6 (shoelace formula)."""
    triangle = np.array([[0, 0], [4, 0], [0, 3]], dtype=float)
    assert polygon_area(triangle) == pytest.approx(6.0)


def test_polygon_area_is_winding_order_independent():
    """Reversing vertex order must not change the (absolute) area.

    The implementation takes np.abs(...), so clockwise and counter-clockwise
    windings of the same polygon must yield the identical area. This is the
    kind of "obvious" invariant that's easy to accidentally break with a
    naive refactor that drops the abs().
    """
    square_ccw = np.array([[0, 0], [1, 0], [1, 1], [0, 1]], dtype=float)
    square_cw = square_ccw[::-1]
    assert polygon_area(square_ccw) == pytest.approx(polygon_area(square_cw))


def test_polygon_area_degenerate_line_is_zero():
    """A degenerate polygon collapsed onto a line has zero area.

    Edge case: three collinear points. If this ever returns something
    other than (approximately) zero, the shoelace implementation is broken.
    """
    line = np.array([[0, 0], [1, 0], [2, 0]], dtype=float)
    assert polygon_area(line) == pytest.approx(0.0, abs=1e-9)


# ---------------------------------------------------------------------------
# resample_polygon
# ---------------------------------------------------------------------------


def test_resample_polygon_returns_requested_point_count():
    """resample_polygon must always return exactly n_points rows.

    This is the contract shape.py relies on positionally: it slices the
    last DEFAULT_N_CONTOUR_VERTICES * 2 columns of the measurements CSV
    assuming every contour was resampled to the same fixed length.
    """
    square = np.array([[0, 0], [1, 0], [1, 1], [0, 1], [0, 0]], dtype=float)
    resampled = resample_polygon(square, n_points=50)
    assert resampled.shape == (50, 2)


def test_resample_polygon_default_n_points_is_100():
    square = np.array([[0, 0], [1, 0], [1, 1], [0, 1], [0, 0]], dtype=float)
    resampled = resample_polygon(square)
    assert resampled.shape == (100, 2)


def test_resample_polygon_endpoints_match_input_endpoints():
    """The first and last resampled points must coincide with the input's
    first and last points (interpolation domain is [0, total_length])."""
    square = np.array([[0, 0], [1, 0], [1, 1], [0, 1], [0, 0]], dtype=float)
    resampled = resample_polygon(square, n_points=10)
    np.testing.assert_allclose(resampled[0], square[0])
    np.testing.assert_allclose(resampled[-1], square[-1])


def test_resample_polygon_single_point_n_1_does_not_crash():
    """Edge case: n_points=1 must not raise (np.linspace(0, d.max(), 1))."""
    square = np.array([[0, 0], [1, 0], [1, 1], [0, 1]], dtype=float)
    resampled = resample_polygon(square, n_points=1)
    assert resampled.shape == (1, 2)


# ---------------------------------------------------------------------------
# reset_starting_point
# ---------------------------------------------------------------------------


def test_reset_starting_point_preserves_point_set():
    """reset_starting_point only rotates the array (roll); it must not
    add, drop or duplicate any point."""
    contour = np.array(
        [[0, 0], [0, 1], [0, 2], [1, 2], [2, 2], [2, 1], [2, 0], [1, 0]],
        dtype=float,
    )
    result = reset_starting_point(contour)
    assert result.shape == contour.shape
    # same multiset of points, order may differ
    original_sorted = sorted(map(tuple, contour))
    result_sorted = sorted(map(tuple, result))
    assert original_sorted == result_sorted


def test_reset_starting_point_picks_point_below_midline_closest_to_mid_x():
    """The chosen starting point must satisfy contour[:, 0] < mid_y (the
    function only considers candidates strictly above the shape's vertical
    midpoint in row/col terms) and be the closest in column-distance to
    mid_x among those candidates.

    Using a simple ring where row 0 is entirely below mid_y, the winning
    point should be the one whose column index is closest to the column
    midpoint.
    """
    # Square ring: rows 0 and 2 are the horizontal edges, cols 0 and 2 the
    # vertical edges. mid_y = 1, mid_x = 1.
    contour = np.array(
        [
            [0, 0],
            [0, 1],
            [0, 2],
            [1, 2],
            [2, 2],
            [2, 1],
            [2, 0],
            [1, 0],
        ],
        dtype=float,
    )
    result = reset_starting_point(contour)
    # The candidate row must be 0 (< mid_y=1), and among row-0 points the
    # one with column closest to mid_x=1 is [0, 1].
    assert list(result[0]) == [0, 1]


# ---------------------------------------------------------------------------
# geometric_median
# ---------------------------------------------------------------------------


def test_geometric_median_of_symmetric_points_is_centroid():
    """For a symmetric point cloud (e.g. square corners), the geometric
    median coincides with the centroid."""
    square = np.array([[0, 0], [2, 0], [2, 2], [0, 2]], dtype=float)
    median = geometric_median(square)
    np.testing.assert_allclose(median, [1.0, 1.0], atol=1e-4)


def test_geometric_median_single_point_returns_itself():
    """Edge case: with a single input point, the median must equal that
    point (no distances to compute, loop should short-circuit)."""
    single = np.array([[3.0, 4.0]])
    median = geometric_median(single)
    np.testing.assert_allclose(median, [3.0, 4.0])


def test_geometric_median_is_robust_to_outlier():
    """The geometric median (unlike the mean) should stay close to the bulk
    of tightly clustered points even when one distant outlier is added."""
    cluster = np.array([[0, 0], [0.1, 0], [0, 0.1], [0.1, 0.1]], dtype=float)
    outlier = np.array([[1000.0, 1000.0]])
    points = np.vstack([cluster, outlier])
    median = geometric_median(points)
    mean = points.mean(axis=0)
    # median must be much closer to the cluster than the mean is
    assert np.linalg.norm(median - [0.05, 0.05]) < np.linalg.norm(
        mean - [0.05, 0.05]
    )


# ---------------------------------------------------------------------------
# get_contours
# ---------------------------------------------------------------------------


def test_get_contours_finds_single_square_blob():
    """A 20x20 binary mask with one 10x10 filled square must yield exactly
    one contour, whose (shoelace) area is close to the square's area.

    The border row/col are zeroed out by get_contours itself, so the blob
    must not touch the image edge for it to be detected as a proper
    external contour.
    """
    mask = np.zeros((20, 20), dtype=bool)
    mask[5:15, 5:15] = True  # 10x10 filled square, away from the border

    contours = get_contours(mask, min_size=1)
    assert len(contours) == 1
    # cv2.findContours (CHAIN_APPROX_NONE) traces the outer boundary of the
    # filled pixels, i.e. the polygon spanning pixel indices [5, 14] on each
    # axis, whose shoelace area is 9x9=81 -- not the 10x10=100 pixel count.
    # Verified directly against get_contours() output, not a guessed tolerance.
    area = polygon_area(contours[0][:, [1, 0]])
    assert area == pytest.approx(81.0)


def test_get_contours_filters_out_blobs_below_min_size():
    """A tiny 2x2 blob must be discarded when min_size exceeds its area."""
    mask = np.zeros((20, 20), dtype=bool)
    mask[5:7, 5:7] = True  # 2x2 blob, area ~ 1 (single-pixel contour area)

    contours = get_contours(mask, min_size=1000)
    assert contours == []


def test_get_contours_empty_mask_returns_no_contours():
    """An all-False mask must return an empty list, not raise."""
    mask = np.zeros((20, 20), dtype=bool)
    contours = get_contours(mask, min_size=1)
    assert contours == []


def test_get_contours_ignores_blob_touching_border():
    """get_contours explicitly zeroes out the outermost ring before finding
    contours, so a blob that only exists in that ring must be invisible."""
    mask = np.zeros((10, 10), dtype=bool)
    mask[0, :] = True  # lives entirely in the row that gets zeroed out

    contours = get_contours(mask, min_size=0)
    assert contours == []


def test_get_contours_finds_two_separate_blobs():
    """Two disjoint blobs must yield two separate contours."""
    mask = np.zeros((30, 30), dtype=bool)
    mask[3:8, 3:8] = True
    mask[20:25, 20:25] = True

    contours = get_contours(mask, min_size=1)
    assert len(contours) == 2
