"""Shared image-processing and geometry helpers used by extract, align and measure.

Every stage of the traitor pipeline (extract -> align -> measure) leans on this
module for segmentation, contour handling, resampling, alignment and colour
analysis. Keeping these routines here avoids duplicating OpenCV/scikit-image
boilerplate across the three CLI commands. `shape` additionally reuses
`geometric_median` for its cluster visualisation.
"""

import warnings
from pathlib import Path

import skimage
import skimage.io
import skimage.measure
import skimage.morphology
import skimage.draw
import skimage.transform
import skimage.color
import sklearn.cluster
import cv2
import numpy as np
from scipy.linalg import orthogonal_procrustes
from scipy.spatial.distance import cdist, euclidean

from typing import Iterable, Tuple, Optional, List


def segment_image(
    image: np.ndarray,
    k: int = 3,
    bg_col: Optional[Iterable[int]] = None,
    n_bg_clusters: int = 1,
) -> np.ndarray:
    """Segment an RGB image into foreground/background via K-Means on raw pixel colour.

    Clusters the image's raw RGB pixel values into `k` colour groups and marks
    the group(s) identified as background (either the largest cluster, or the
    cluster(s) closest to `bg_col` if given) as False in the returned mask.

    Args:
        image: Input image as an array (H, W, 3).
        k: Number of K-Means colour clusters.
        bg_col: Optional RGB triplet used to pick the background cluster by
            colour distance instead of by cluster size.
        n_bg_clusters: Number of clusters to treat as background.

    Returns:
        Binary mask (H, W) where True marks foreground pixels.
    """
    pixel_values = image.reshape((-1, 3)).astype(np.float32)

    _, labels, (centers) = cv2.kmeans(
        pixel_values,
        k,
        None,
        (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 100, 0.1),
        10,
        cv2.KMEANS_RANDOM_CENTERS,
    )
    labels: np.ndarray = labels.flatten()  # type: ignore

    # assume that the cluster with highest number of members (pixels) is background
    if bg_col is None:
        lab, counts = np.unique(labels, return_counts=True)
        bg_labels = np.argsort(counts)[::-1][:n_bg_clusters]
    # find cluster closest to background color
    else:
        bg_col = np.array(bg_col)
        centers = np.uint8(centers)
        distances = np.sqrt(np.sum((bg_col - centers) ** 2, axis=1))

        bg_labels = np.argsort(distances)[:n_bg_clusters]

    bin_image = np.zeros((image.shape[0], image.shape[1]), dtype=bool)
    bin_image[(~np.isin(labels, bg_labels)).reshape(bin_image.shape)] = True

    return bin_image


def segment_image2(
    image: np.ndarray,
    k: int = 3,
    bg_col: Optional[Iterable[int]] = None,
    n_bg_clusters: int = 1,
) -> np.ndarray:
    """Segment an RGB image into foreground/background via K-Means on Lab chroma.

    Same strategy as `segment_image`, but clusters on the `a`/`b` channels of
    CIE Lab colour space instead of raw RGB, so that lighting/brightness
    differences don't split what should be a single background cluster. This
    is the segmenter `extract` uses by default (non-adaptive path).

    Args:
        image: Input image as an array (H, W, 3), RGB order.
        k: Number of K-Means colour clusters.
        bg_col: Optional RGB triplet used to pick the background cluster by
            colour distance instead of by cluster size.
        n_bg_clusters: Number of clusters to treat as background.

    Returns:
        Binary mask (H, W) where True marks foreground pixels.
    """
    # lab color space to ignore "brightness"
    image = skimage.color.rgb2lab(image)

    pixel_values = image[:, :, [1, 2]].reshape((-1, 2)).astype(np.float32)

    _, labels, (centers) = cv2.kmeans(
        pixel_values,
        k,
        None,
        (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 100, 0.1),
        10,
        cv2.KMEANS_RANDOM_CENTERS,
    )
    labels: np.ndarray = labels.flatten()  # type: ignore

    # assume that the cluster with highest number of members (pixels) is background
    if bg_col is None:
        lab, counts = np.unique(labels, return_counts=True)
        bg_labels = np.argsort(counts)[::-1][:n_bg_clusters]
    # find cluster closest to background color
    else:
        bg_col = skimage.color.rgb2lab(np.array(bg_col))[[1, 2]]
        centers = np.uint8(centers)
        distances = np.sqrt(np.sum((bg_col - centers) ** 2, axis=1))

        bg_labels = np.argsort(distances)[:n_bg_clusters]

    bin_image = np.zeros((image.shape[0], image.shape[1]), dtype=bool)
    bin_image[(~np.isin(labels, bg_labels)).reshape(bin_image.shape)] = True

    return bin_image


def _segment_image_approx(
    image: np.ndarray,
    k: int = 2,
    bg_col: Optional[Iterable[int]] = None,
    n_bg_clusters: int = 1,
    n_pixels: int = 10000,
) -> np.ndarray:
    pixel_values = image.reshape((-1, 3)).astype(np.float32)

    import sklearn.cluster

    km = sklearn.cluster.KMeans(n_clusters=k, random_state=0)
    km.fit(
        pixel_values[np.random.choice(np.arange(pixel_values.shape[0]), n_pixels), :]
    )

    labels = km.predict(pixel_values)
    centers = km.cluster_centers_

    # assume that cluster with most pixels is background
    if bg_col is None:
        _, counts = np.unique(labels, return_counts=True)
        bg_labels = np.argsort(counts)[::-1][:n_bg_clusters]
    # find cluster closest to background color
    else:
        bg_col = np.array(bg_col)
        centers = np.uint8(centers)
        distances = np.sqrt(np.sum((bg_col - centers) ** 2, axis=1))

        bg_labels = np.argsort(distances)[:n_bg_clusters]

    bin_image = np.zeros((image.shape[0], image.shape[1]), dtype=bool)
    bin_image[(~np.isin(labels, bg_labels)).reshape(bin_image.shape)] = True

    return bin_image


def get_contours(bin_image: np.ndarray, min_size: float) -> List[np.ndarray]:
    """Extract external contours from a binary mask, discarding small blobs.

    The mask's outer border is cleared first so that objects touching the
    image edge don't produce an artificial contour along the border itself.

    Args:
        bin_image: Binary (or 0/255) mask.
        min_size: Minimum polygon area (in `polygon_area` units) for a
            contour to be kept.

    Returns:
        List of contours as (N, 2) arrays of (row, col) points, one per
        detected object larger than `min_size`.
    """
    bin_image = bin_image.copy()
    bin_image[:, 0] = False
    bin_image[:, -1] = False
    bin_image[0, :] = False
    bin_image[-1, :] = False

    contours, hierarchy = cv2.findContours(
        bin_image.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE
    )
    contours = [c[:, -1, [1, 0]] for c in contours]
    contours = [c for c in contours if polygon_area(c[:, [1, 0]]) > min_size]

    return contours


def _count_objects_approx(
    bin_image: np.ndarray,
    scale: Optional[float] = None,
) -> int:
    if scale is None:
        scale = 1000 / np.max(bin_image.shape)

    contours, _ = cv2.findContours(
        skimage.transform.rescale(bin_image, scale).astype(np.uint8),
        cv2.RETR_EXTERNAL,
        cv2.CHAIN_APPROX_NONE,
    )
    contours = [c[:, -1, [1, 0]] for c in contours]

    return len(contours)


def segment_image_adaptive(
    image: np.ndarray,
    bg_col: Optional[Iterable[int]] = None,
    n_pixels: int = 10000,
    scale: Optional[float] = None,
) -> np.ndarray:
    bin_image_k2 = _segment_image_approx(
        image, k=2, bg_col=bg_col, n_bg_clusters=1, n_pixels=n_pixels
    )
    bin_image_k3 = _segment_image_approx(
        image, k=3, bg_col=bg_col, n_bg_clusters=1, n_pixels=n_pixels
    )

    counts_k2 = _count_objects_approx(bin_image_k2, scale=scale)
    counts_k3 = _count_objects_approx(bin_image_k3, scale=scale)

    diff_counts = abs(counts_k2 - counts_k3)
    max_count = max(counts_k2, counts_k3)
    if diff_counts / max_count < 0.20:
        warnings.warn(
            "Adaptive segmentation uncertain. Please check the segmentation results."
        )

    if counts_k2 <= counts_k3:
        return bin_image_k2

    return bin_image_k3


def polygon_area(xy: np.ndarray) -> np.ndarray:
    """Compute a polygon's area using the shoelace formula.

    Args:
        xy: (N, 2) array of polygon vertex coordinates, in order.

    Returns:
        The polygon's area (always non-negative, regardless of winding order).
    """
    return 0.5 * np.abs(
        np.dot(xy[:, 0], np.roll(xy[:, 1], 1)) - np.dot(xy[:, 1], np.roll(xy[:, 0], 1))
    )


def resample_polygon(xy: np.ndarray, n_points: int = 100) -> np.ndarray:
    """Resample a polygon's outline to exactly `n_points`, evenly spaced by arc length.

    This is what makes contours from different images comparable: every
    resampled contour has the same number of vertices, positioned at equal
    fractions of the perimeter, regardless of how many raw points the
    original contour had.

    Args:
        xy: (N, 2) array of polygon vertex coordinates, in order.
        n_points: Number of output points, evenly spaced along the perimeter.

    Returns:
        (n_points, 2) array of resampled coordinates.
    """
    # Cumulative Euclidean distance between successive polygon points.
    # This will be the "x" for interpolation
    d = np.cumsum(np.r_[0, np.sqrt((np.diff(xy, axis=0) ** 2).sum(axis=1))])

    # get linearly spaced points along the cumulative Euclidean distance
    d_sampled = np.linspace(0, d.max(), n_points)

    # interpolate x and y coordinates
    xy_interp = np.c_[
        np.interp(d_sampled, d, xy[:, 0]),
        np.interp(d_sampled, d, xy[:, 1]),
    ]

    return xy_interp


def get_minsize_adaptive(
    bin_image: np.ndarray,
) -> int:
    import sklearn
    import sklearn.cluster

    contours = get_contours(bin_image, min_size=1)
    contours_sizes = np.array([polygon_area(c) for c in contours])

    _, cl, _ = sklearn.cluster.k_means(contours_sizes.reshape(-1, 1), 2, random_state=0)
    cl_mean_sizes = [np.mean(contours_sizes[cl == i]) for i in np.unique(cl)]
    max_noise_size = contours_sizes[cl == np.argmin(cl_mean_sizes)].max()
    min_obj_size = contours_sizes[cl == np.argmax(cl_mean_sizes)].min()

    min_size = np.ceil(max_noise_size)

    if min_size > min_obj_size:
        warnings.warn(
            "Could not clearly separate noise from objects. Please check segmentation results."
        )

    return min_size


def get_minsize_adaptive2(
    bin_image: np.ndarray,
) -> int:
    import sklearn
    import sklearn.cluster

    contours = get_contours(bin_image, min_size=1)
    contours_sizes = np.array([polygon_area(c) for c in contours])

    min_size = contours_sizes.mean() * 1.0 / 3.0

    return min_size


def filter_bin_image(
    bin_image: np.ndarray,
    min_size: int = 256,
    area_threshold: int = 256,
) -> np.ndarray:
    """Clean up a binary mask: erode/dilate noise, drop small blobs, fill small holes.

    Args:
        bin_image: Binary mask to clean up.
        min_size: Minimum object size (in pixels) to keep; smaller blobs are
            treated as noise and removed.
        area_threshold: Maximum hole size (in pixels) to fill inside kept objects.

    Returns:
        The cleaned binary mask.
    """
    bin_image = skimage.morphology.binary_erosion(bin_image)
    bin_image = skimage.morphology.binary_dilation(bin_image)
    bin_image = skimage.morphology.remove_small_objects(bin_image, min_size=min_size)
    bin_image = skimage.morphology.remove_small_holes(
        bin_image, area_threshold=area_threshold
    )

    return bin_image


def get_bbox(
    contour: np.ndarray,
    padding: Iterable[int] = (5, 5, 5, 5),
    image_shape: Optional[Iterable[int]] = None,
) -> np.ndarray:
    """Compute a padded, image-clamped bounding box around a contour.

    Args:
        contour: (N, 2) array of (row, col) contour points.
        padding: Padding in pixels as (top, bottom, right, left).
        image_shape: If given, clamps the bounding box to stay within these
            image bounds instead of extending past the image edges.

    Returns:
        Bounding box as `[x1, y1, x2, y2]`.
    """
    padding = np.array(padding)

    y1, x1 = np.floor(contour.min(axis=0)).astype(int) - [padding[0], padding[3]]
    y2, x2 = np.ceil(contour.max(axis=0)).astype(int) + [padding[1], padding[2]]

    y1 = max(0, y1)
    x1 = max(0, x1)
    y2 = max(0, y2)
    x2 = max(0, x2)
    if not image_shape is None:
        image_shape = np.array(image_shape)
        y1 = min(y1, image_shape[0] - 1)
        x1 = min(x1, image_shape[1] - 1)
        y2 = min(y2, image_shape[0] - 1)
        x2 = min(x2, image_shape[1] - 1)

    return np.array([x1, y1, x2, y2])


def extract_subimage(
    contour: np.ndarray,
    image: np.ndarray,
    padding: Iterable[int] = (5, 5, 5, 5),
    remove_background: bool = False,
) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Crop the bounding box around a contour out of an image, with its mask.

    Args:
        contour: (N, 2) array of (row, col) contour points.
        image: Full image to crop from.
        padding: Padding in pixels as (top, bottom, right, left), passed to
            `get_bbox`.
        remove_background: If True, zero out every pixel outside the contour
            mask in the returned subimage.

    Returns:
        Tuple of `(sub_image, mask, bbox)`: the cropped image, its boolean
        contour mask (same shape as `sub_image`'s first two dims), and the
        bounding box used for the crop.
    """
    padding = np.array(padding)

    bbox = get_bbox(contour=contour, padding=padding, image_shape=image.shape)

    sub_image: np.ndarray = image[bbox[1] : bbox[3], bbox[0] : bbox[2]].copy()
    mask = skimage.draw.polygon2mask(
        (sub_image.shape[0], sub_image.shape[1]), contour - [bbox[1], bbox[0]]
    )
    if remove_background:
        sub_image[~mask, :] = 0

    return sub_image, mask, bbox


def rotate_upright(points: np.ndarray, box_type: str = "ellipse"):
    """Rotate a set of points so their fitted bounding shape is axis-aligned.

    Fits either a minimum-area rectangle or an ellipse to `points`, then
    rotates all points around their centroid by the angle needed to make
    that fitted shape upright. Used by `align` to give every extracted
    contour a consistent orientation before comparison.

    Args:
        points: (N, 2) array of point coordinates.
        box_type: Shape to fit before computing the rotation angle: "box"
            (`cv2.minAreaRect`) or "ellipse" (`cv2.fitEllipse`).

    Returns:
        Tuple of `(points_rot, angle)`: the rotated points and the rotation
        angle in degrees.

    Raises:
        ValueError: If `box_type` is neither "box" nor "ellipse".
    """
    if box_type == "box":
        xy, wh, angle = cv2.minAreaRect(points)
    elif box_type == "ellipse":
        xy, wh, angle = cv2.fitEllipse(points)
    else:
        msg = f'Unknown box_type "{box_type}".'
        raise ValueError(msg)

    theta = np.radians(angle)
    c, s = np.cos(theta), np.sin(theta)
    R = np.array(((c, -s), (s, c)))

    points_rot: np.ndarray = points - points.mean(axis=0)
    points_rot = points_rot.dot(R)
    points_rot += points.mean(axis=0)

    return points_rot, angle


def align_shapes(a: np.ndarray, b: np.ndarray):
    """Find the best rotational alignment of contour `b` onto reference `a`.

    Both contours are first centred and scale-normalised. Since contour
    starting points are arbitrary, this tries every possible rotation of
    `b`'s point order (via `orthogonal_procrustes`) and keeps whichever
    alignment minimises disparity with `a`. Used by `align` to make contours
    from different images directly comparable point-by-point.

    Args:
        a: (N, 2) reference contour, used as-is (not cyclically shifted).
        b: (N, 2) contour to align onto `a`. Must have the same number of
            points as `a`.

    Returns:
        Tuple of `(b_aligned, best_i, best_rotation, best_scale, best_disparity)`:
        the rotated/aligned version of `b`, the index at which `b` was cut to
        find the best starting point, the rotation matrix, the Procrustes
        scale factor, and the resulting disparity (sum of squared differences).
    """
    a = np.array(a, dtype=np.double, copy=True)
    b = np.array(b, dtype=np.double, copy=True)

    a -= np.mean(a, 0)
    b -= np.mean(b, 0)

    norm1 = np.linalg.norm(a)
    norm2 = np.linalg.norm(b)

    a /= norm1
    b /= norm2

    best_rotation, best_scale = orthogonal_procrustes(a, b)
    best_disparity = np.sum(np.square(a - b.dot(best_rotation.T)))
    best_i = 0
    for i in range(1, b.shape[0]):
        cur_b = np.r_[
            b[
                i:,
            ],
            b[
                :i,
            ],
        ]

        rot, scale = orthogonal_procrustes(a, cur_b)
        disparity = np.sum(np.square(a - cur_b.dot(rot.T)))

        if disparity < best_disparity:
            best_disparity = disparity
            best_rotation = rot
            best_scale = scale
            best_i = i

    return b.dot(best_rotation.T), best_i, best_rotation, best_scale, best_disparity


def primary_colors(
    image: np.ndarray, mask: Optional[np.ndarray] = None, n_colors: int = 5
):
    """Find the dominant colours of an image (or masked region) via K-Means.

    Args:
        image: Input image as an array (H, W, C).
        mask: Optional mask restricting which pixels are clustered (only
            non-zero positions are considered). If None, all pixels are used.
        n_colors: Number of K-Means colour clusters to fit.

    Returns:
        Tuple of `(colors, counts)`: cluster centre colours and their pixel
        counts, both sorted from most to least common.
    """
    km = sklearn.cluster.KMeans(n_clusters=n_colors, n_init=3, random_state=0)

    if not mask is None:
        pixel_values = image[mask != 0].reshape((-1, image.shape[2]))
    else:
        pixel_values = image.reshape((-1, image.shape[2]))

    cl: np.ndarray = km.fit_predict(pixel_values)
    _, counts = np.unique(cl, return_counts=True)
    colors: np.ndarray = km.cluster_centers_
    colors = colors.clip(min=0.0)

    order = np.flip(np.argsort(counts))

    colors = colors[order]
    counts = counts[order].astype(int)

    return colors, counts


def resize_image(
    image: np.ndarray,
    width: Optional[int] = None,
    height: Optional[int] = None,
    order: int = 1,
):
    """Resize an image to a target width or height, preserving aspect ratio.

    Args:
        image: Input image.
        width: Target width in pixels. Ignored if `height` is given.
        height: Target height in pixels. Takes precedence over `width` if
            both are given.
        order: Interpolation order passed to `skimage.transform.resize`
            (0 = nearest, 1 = bilinear, etc.).

    Returns:
        The resized image, or the original image unchanged if neither
        `width` nor `height` is given.
    """
    h, w = image.shape[:2]

    if width is None and height is None:
        return image

    if not height is None:
        ratio = height / h
        width = int(w * ratio)
    elif not width is None:
        ratio = width / w
        height = int(h * ratio)

    return skimage.transform.resize(image, (height, width), order=order)


def reset_starting_point(contour: np.ndarray) -> np.ndarray:
    """Cyclically shift a contour so it starts at the point closest to the top-middle.

    Contours from `cv2.findContours` start at an arbitrary point. Forcing a
    consistent starting point (nearest the horizontal midpoint, above the
    vertical midpoint) makes contours from different objects comparable
    without running full alignment. Used by `measure` before writing contour
    coordinates to the CSV.

    Args:
        contour: (N, 2) array of (row, col) contour points.

    Returns:
        The same points, cyclically shifted to start near the top-middle.
    """
    best_i = 0
    best_d = np.inf
    mid_x = (contour[:, 1].max() - contour[:, 1].min()) / 2 + contour[:, 1].min()
    mid_y = (contour[:, 0].max() - contour[:, 0].min()) / 2 + contour[:, 0].min()
    for i in range(contour.shape[0]):
        d = np.abs(contour[i, 1] - mid_x)
        if d < best_d and contour[i, 0] < mid_y:
            best_d = d
            best_i = i
    return np.r_[
        contour[
            best_i:,
        ],
        contour[
            :best_i,
        ],
    ]


# source: https://stackoverflow.com/a/30305181/5665958
def geometric_median(X, eps=1e-5):
    """Compute the geometric median of a set of points via Weiszfeld's algorithm.

    The geometric median is the point minimising the sum of Euclidean
    distances to all points in `X`; unlike the arithmetic mean, it is robust
    to outliers. Used by `shape` to find a representative point per cluster
    in PCA space for cluster visualisation.

    Args:
        X: (n_samples, n_dims) array of points.
        eps: Convergence tolerance; iteration stops once successive estimates
            move less than this distance.

    Returns:
        A 1D array of shape `(n_dims,)` -- NOT `(1, n_dims)`. Callers that
        feed this into APIs expecting a 2D sample matrix (e.g.
        `sklearn`'s `inverse_transform`) must reshape it themselves, e.g.
        with `.reshape(1, -1)`.
    """
    y = np.mean(X, 0)

    while True:
        D = cdist(X, [y])
        nonzeros = (D != 0)[:, 0]

        Dinv = 1 / D[nonzeros]
        Dinvs = np.sum(Dinv)
        W = Dinv / Dinvs
        T = np.sum(W * X[nonzeros], 0)

        num_zeros = len(X) - np.sum(nonzeros)
        if num_zeros == 0:
            y1 = T
        elif num_zeros == len(X):
            return y
        else:
            R = (T - y) * Dinvs
            r = np.linalg.norm(R)
            rinv = 0 if r == 0 else num_zeros / r
            y1 = max(0, 1 - rinv) * T + min(1, rinv) * y

        if euclidean(y, y1) < eps:
            return y1

        y = y1
