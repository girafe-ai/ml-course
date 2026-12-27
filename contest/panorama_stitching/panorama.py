"""Provided experiments, OpenCV baselines and display helpers. Keep beside the notebook."""

from __future__ import annotations

import hashlib
import tarfile
from pathlib import Path
from tempfile import gettempdir
from time import perf_counter
from typing import TYPE_CHECKING
from urllib.request import urlopen

import cv2 as cv
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import stitching
from PIL import Image, ImageOps
from tqdm.auto import tqdm

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence

Array = np.ndarray
Features = tuple[Array, Array]
Scenes = dict[str, list[tuple[Array, Array]]]

OXFORD = "https://www.robots.ox.ac.uk/~vgg/research/affine/det_eval_files/"
HASHES = {
    "bikes.tar.gz": "3b95c49accadfd71e63c2fa0f7602abcbadd87d7f53ff54eb1efb15210d19e0c",
    "boat.tar.gz": "6e5721f37fbf9c3e974fd05935a42c1670f3e71aa3e5b218807ea046a068c603",
    "graf.tar.gz": "999871b945ee968a00a0d5f9af957d1382fb9dae1511cdee9553366817b53b5b",
    "leuven.tar.gz": "9b1ade6e64e5b27eee43463ff8f9ad2bd2f9c6911666e93de2634f3a5c0fe5dc",
}


def fetch(name: str, cache: Path) -> Path:
    """Cache a verified Oxford archive.

    Args:
        name: Archive filename.
        cache: Local download directory.

    Returns:
        Path to the verified archive.
    """
    path = cache / name
    if not path.exists():
        cache.mkdir(parents=True, exist_ok=True)
        with urlopen(OXFORD + name, timeout=60) as response:
            data = response.read()
        if hashlib.sha256(data).hexdigest() != HASHES[name]:
            raise ValueError(f"Unexpected contents at {OXFORD}{name}")
        path.write_bytes(data)
    elif hashlib.sha256(path.read_bytes()).hexdigest() != HASHES[name]:
        raise ValueError(f"Remove corrupt download {path} and retry")
    return path


def resize(image: Array, limit: int = 480) -> tuple[Array, Array]:
    """Downsample an image while preserving its aspect ratio.

    Args:
        image: RGB pixels.
        limit: Maximum length of either side in pixels.

    Returns:
        Resized image and the source-to-output pixel-center transform.
    """
    height, width = image.shape[:2]
    factor = min(1, limit / max(width, height))
    size = round(width * factor), round(height * factor)
    sx, sy = size[0] / width, size[1] / height
    matrix = np.array([[sx, 0, (sx - 1) / 2], [0, sy, (sy - 1) / 2], [0, 0, 1]])
    return cv.resize(image, size, interpolation=cv.INTER_AREA), matrix


def photo(path: str | Path, limit: int = 480) -> Array:
    """Read a photograph, respecting its display orientation.

    Args:
        path: Local image file.
        limit: Maximum output side length in pixels.

    Returns:
        RGB pixels with shape `(height, width, 3)`.
    """
    with Image.open(path) as image:
        return resize(np.asarray(ImageOps.exif_transpose(image).convert("RGB")), limit)[0]


def load_data(cache: str | Path | None = None) -> Scenes:
    """Read the six Oxford frames in each sequence and adjust their homographies.

    Args:
        cache: Optional directory for the original archives.

    Returns:
        Scene names mapped to pairs of resized frames and maps from frame one.
    """
    cache = Path(cache) if cache else Path(gettempdir()) / "girafe-panorama"
    sequences = {}
    for name in ("graf", "boat", "leuven", "bikes"):
        frames = []
        extension = "pgm" if name == "boat" else "ppm"
        with tarfile.open(fetch(name + ".tar.gz", cache)) as archive:
            for i in range(1, 7):
                data = archive.extractfile(f"img{i}.{extension}").read()
                image = cv.imdecode(np.frombuffer(data, np.uint8), cv.IMREAD_COLOR)
                rgb, scale = resize(cv.cvtColor(image, cv.COLOR_BGR2RGB))
                if i == 1:
                    inverse = np.linalg.inv(scale)
                    matrix = np.eye(3)
                else:
                    matrix = scale @ np.loadtxt(archive.extractfile(f"H1to{i}p")) @ inverse
                frames.append((rgb, matrix))
        sequences[name] = frames
    return sequences


def show(
    images: Sequence[Array | None], titles: Sequence[str], columns: int = 2, height: float = 3.7
) -> None:
    """Show a gallery with a caption for each image.

    Args:
        images: Image arrays or empty panels for failed fits.
        titles: Captions in image order.
        columns: Panels per row.
        height: Height of one row in inches.
    """
    rows = (len(images) + columns - 1) // columns
    _, axes = plt.subplots(
        rows, columns, figsize=(13, rows * height), squeeze=False, layout="constrained"
    )
    for axis in axes.flat:
        axis.axis("off")
    for axis, image, title in zip(axes.flat, images, titles):
        if image is not None:
            axis.imshow(image, cmap="gray")
        axis.set_title(title)
    plt.show()


def manual_alignment(
    left: Array,
    central: Array,
    left_ab: Array,
    central_ab: Array,
    tx: float,
    ty: float,
    angle_deg: float,
) -> Array:
    """Compare translation with a rotation about landmark A followed by the same shift.

    Args:
        left: Moving rooftop photograph.
        central: Fixed rooftop photograph.
        left_ab: Two marked (x, y) points in the left image.
        central_ab: The corresponding points in the central image.
        tx: Horizontal shift in pixels, positive to the right.
        ty: Vertical shift in pixels, positive downwards.
        angle_deg: Counterclockwise rotation in degrees.

    Returns:
        Full panorama for the chosen rotation and shift, anchored on the central view.
    """
    _, axes = plt.subplots(2, 2, figsize=(13, 7), layout="constrained")
    moving, fixed = "#ffb627", "#38e5ff"
    for axis, image, points, name, color in (
        (axes[0, 0], left, left_ab, "Left", moving),
        (axes[0, 1], central, central_ab, "Central", fixed),
    ):
        axis.imshow(image)
        axis.set_ylim(len(image) - 1, len(image) // 2)
        axis.plot(*points.T, "o-", color=color, markeredgecolor="black", lw=2)
        for label, point in zip("AB", points, strict=True):
            axis.annotate(
                label,
                point,
                (0, 9),
                textcoords="offset points",
                ha="center",
                bbox={"facecolor": color, "edgecolor": "none", "pad": 2},
            )
        distance = np.linalg.norm(points[1] - points[0])
        axis.set_title(f"{name}  ·  A to B = {distance:.1f} px")
        axis.axis("off")

    height, width = central.shape[:2]
    translation = np.array([[1.0, 0, tx], [0, 1.0, ty]])
    rigid = cv.getRotationMatrix2D(tuple(left_ab[0]), angle_deg, 1.0)
    rigid[:, 2] += (tx, ty)
    for axis, transform, title in (
        (axes[1, 0], translation, "Translation"),
        (axes[1, 1], rigid, f"Translation + rotation ({angle_deg:g}°)"),
    ):
        mapped = cv.transform(left_ab[None], transform)[0]
        errors = np.linalg.norm(mapped - central_ab, axis=1)
        # Equal weights keep both edges visible even near the edge of the moving image.
        warped = cv.warpAffine(
            left, transform, (width, height), dst=central.copy(), borderMode=cv.BORDER_TRANSPARENT
        )
        axis.imshow(cv.addWeighted(warped, 0.5, central, 0.5, 0))
        axis.plot(*central_ab.T, "o-", color=fixed, markerfacecolor="none", ms=13, mew=2)
        axis.plot(*mapped.T, "o--", color=moving, markeredgecolor="black", ms=7)
        axis.set_xlim(central_ab[0, 0] - 65, central_ab[1, 0] + 90)
        axis.set_ylim(height - 1, central_ab[:, 1].min() - 110)
        axis.set_title(f"{title}  ·  A misses by {errors[0]:.1f} px, B by {errors[1]:.1f} px")
        axis.axis("off")
    plt.show()
    matrix = np.vstack((rigid, [0, 0, 1]))
    return stitching.blend([left, central], [matrix, np.eye(3)])


def draw_matches(first: Array, second: Array, src: Array, dst: Array, mask: Array) -> None:
    """Show up to 80 pairs and count accepted and rejected matches.

    Args:
        first: Source image.
        second: Destination image.
        src: Source coordinates.
        dst: Corresponding destination coordinates.
        mask: Boolean acceptance flag per pair.
    """
    _, axis = plt.subplots(figsize=(13, 5), layout="constrained")
    height = max(len(first), len(second))
    offset = first.shape[1]
    canvas = np.zeros((height, offset + second.shape[1], 3), np.uint8)
    canvas[: len(first), :offset] = first
    canvas[: len(second), offset:] = second
    axis.imshow(canvas)
    for i in np.linspace(0, len(src) - 1, min(80, len(src)), dtype=int):
        axis.plot(
            [src[i, 0], offset + dst[i, 0]],
            [src[i, 1], dst[i, 1]],
            ".-",
            color="#53ff9d" if mask[i] else "#ff4b53",
            lw=0.95,
            ms=4,
        )
    axis.set_title(f"Green: {np.sum(mask)} / {len(mask)}   ·   Red: {np.sum(~mask)}")
    axis.axis("off")
    plt.show()


def draw_points(image: Array, points: Array) -> Array:
    """Mark up to 160 features with circles at their detection scales.

    Args:
        image: RGB photograph.
        points: Rows of horizontal position, vertical position and scale.

    Returns:
        A copy of the image with marked features.
    """
    result = image.copy()
    for point in points[:160]:
        cv.circle(
            result,
            tuple(np.rint(point[:2]).astype(int)),
            max(2, round(point[2])),
            (90, 255, 160),
            1,
            cv.LINE_AA,
        )
    return result


def patches(image: Array, points: Array) -> Array:
    """Compute an upright intensity baseline without orientation alignment.

    Args:
        image: RGB image.
        points: Rows beginning with pixel coordinates in horizontal, vertical order.

    Returns:
        Mean-centered, L2-normalized patches, one flattened row per point.
    """
    gray = stitching.gray(image)
    raw = np.array(
        [cv.getRectSubPix(gray, (16, 16), tuple(map(float, point[:2]))) for point in points],
        np.float32,
    ).reshape(len(points), 256)
    raw -= raw.mean(axis=1, keepdims=True)
    return raw / np.maximum(1e-8, np.linalg.norm(raw, axis=1, keepdims=True))


def invariance(image: Array) -> pd.DataFrame:
    """Follow the same keypoints as the image rotates or changes brightness.

    Args:
        image: Reference RGB image.

    Returns:
        Mean descriptor distance for each change, value and descriptor.
    """
    points = stitching.SimpleSIFT().detect(image)
    height, width = image.shape[:2]
    center = np.array([width / 2, height / 2])
    interior = np.linalg.norm(points[:, :2] - center, axis=1) + 9 * points[:, 2] < min(center)
    points = points[interior][:40]

    def describe(frame: Array, coords: Array) -> tuple[Array, Array, Array]:
        """Compute all three descriptors at the same physical locations.

        Args:
            frame: Transformed RGB image.
            coords: Corresponding keypoints and scales.

        Returns:
            Normalized patches, upright descriptors and aligned descriptors.
        """
        return (
            patches(frame, coords),
            stitching.SimpleSIFT(align=False).compute(frame, coords),
            stitching.SimpleSIFT().compute(frame, coords),
        )

    reference = describe(image, points)
    rows = []
    for kind, values in (
        ("Rotation (degrees)", range(0, 181, 30)),
        ("Brightness gain", [0.25, 0.5, 0.75, 1, 1.25, 1.5]),
    ):
        for value in values:
            angle = value if kind.startswith("Rotation") else 0
            affine = cv.getRotationMatrix2D(tuple(center), angle, 1)
            frame = cv.warpAffine(image, affine, (width, height))
            if kind.startswith("Brightness"):
                frame = np.clip(frame * value, 0, 255).astype(np.uint8)
            coords = points.copy()
            coords[:, :2] = cv.transform(points[None, :, :2].copy(), affine)[0]
            current = describe(frame, coords)
            for label, base, other in zip(
                ("Patch", "Upright", "Aligned"),
                reference,
                current,
            ):
                rows.append((kind, value, label, np.linalg.norm(base - other, axis=1).mean()))
    return pd.DataFrame(rows, columns=["change", "value", "descriptor", "distance"])


def cv_fit(src: Array, dst: Array, threshold: float = 3, budget: int = 300) -> tuple[Array, Array]:
    """Fit the OpenCV RANSAC baseline.

    Args:
        src: Source points.
        dst: Paired target points.
        threshold: Inlier tolerance in pixels.
        budget: Maximum number of draws.

    Returns:
        Source-to-target homography and Boolean inlier mask.

    Raises:
        ValueError: Fewer than four pairs or no valid estimate.
    """
    if len(src) < 4:
        raise ValueError("Fewer than four matches")
    matrix, mask = cv.findHomography(src, dst, cv.RANSAC, threshold, maxIters=budget)
    if matrix is None:
        raise ValueError("OpenCV could not fit a homography")
    return matrix, mask.ravel().astype(bool)


def corner_error(matrix: Array, truth: Array, vertices: Array) -> float:
    """Compare two transformations at the image corners.

    Args:
        matrix: Estimated transformation.
        truth: Reference transformation.
        vertices: Four corner coordinates in the source image.

    Returns:
        Mean Euclidean discrepancy in destination pixels.
    """
    projected = cv.perspectiveTransform(vertices[None], matrix.astype(float))[0]
    expected = cv.perspectiveTransform(vertices[None], truth.astype(float))[0]
    return float(np.linalg.norm(projected - expected, axis=1).mean())


def synthetic(fraction: float, seed: int, noise: float = 0.6) -> tuple[Array, Array, Array]:
    """Generate correspondences with random outliers and Gaussian noise.

    Args:
        fraction: Proportion of random destinations.
        seed: Random seed.
        noise: Coordinate standard deviation in pixels.

    Returns:
        Source points, corrupted target points and the original transformation.
    """
    rng = np.random.default_rng(seed)
    truth = np.array([[1.05, 0.04, 23], [-0.02, 0.98, 18], [0.0004, 0.0002, 1]])
    src = rng.uniform([0, 0], [400, 300], (80, 2))
    dst = cv.perspectiveTransform(src[None], truth)[0] + rng.normal(0, noise, src.shape)
    count = round(fraction * len(src))
    dst[:count] = rng.uniform([0, 0], [400, 300], (count, 2))
    return src, dst, truth


def robustness() -> pd.DataFrame:
    """Compare DLT and two RANSAC solvers on the same random trials.

    Returns:
        Per-trial errors and success flags, including failures.
    """
    corners = np.array([[0, 0], [400, 0], [400, 300], [0, 300]], float)
    rows = []
    for fraction in (0, 0.25, 0.5, 0.65, 0.8):
        for seed in range(6):
            src, dst, truth = synthetic(fraction, seed)
            matrix = stitching.DLTHomography().fit(src, dst)
            rows.append((fraction, "All matches", 0, corner_error(matrix, truth, corners)))
            for budget in (10, 50, 200):
                for method in ["Student", "OpenCV"]:
                    try:
                        if method == "OpenCV":
                            matrix, _ = cv_fit(src, dst, budget=budget)
                        else:
                            matrix, _ = stitching.RANSACHomography(
                                iterations=budget, seed=seed
                            ).fit(src, dst)
                        error = corner_error(matrix, truth, corners)
                    except ValueError:
                        error = np.inf
                    rows.append((fraction, method, budget, error))
    table = pd.DataFrame(rows, columns=["outliers", "method", "budget", "error"])
    table["success"] = table.error <= 5
    return table


def extract(image: Array, method: str, limit: int = 500) -> Features:
    """Extract a capped set of features for the benchmark.

    Args:
        image: RGB view.
        method: Student, Patch, SIFT, AKAZE or ORB.
        limit: Maximum number of keypoints.

    Returns:
        Pixel coordinates and the corresponding descriptor rows.
    """
    if method == "Student":
        return stitching.SimpleSIFT(max_features=limit).detectAndCompute(image)
    if method == "AKAZE":
        # OpenCV 5 moved AKAZE out of the main module and into opencv-contrib-python.
        module = cv if hasattr(cv, "AKAZE_create") else cv.xfeatures2d
        detector = module.AKAZE_create()
    elif method == "ORB":
        detector = cv.ORB_create()
    else:
        detector = cv.SIFT_create()
    gray = cv.cvtColor(image, cv.COLOR_RGB2GRAY)
    if method == "Patch":
        keys = detector.detect(gray, None)
        points = np.array(
            [key.pt for key in sorted(keys, key=lambda key: -key.response)[:limit]]
        ).reshape(-1, 2)
        return points, patches(image, points)
    keys, desc = detector.detectAndCompute(gray, None)
    if not keys:
        return np.empty((0, 2)), np.empty((0, 0))
    order = np.argsort([-key.response for key in keys])[:limit]
    return np.array([keys[i].pt for i in order]), desc[order]


def matches(left: Features, right: Features, ratio: float) -> tuple[Array, Array]:
    """Match descriptors and gather accepted coordinates.

    Args:
        left: Source coordinates and descriptors.
        right: Target coordinates and descriptors.
        ratio: Ratio threshold passed to the student filter.

    Returns:
        Two arrays of paired coordinates.
    """
    first, second = left[0], right[0]
    pairs = stitching.nearest_two(left[1], right[1])
    selected = stitching.ratio_test(pairs, ratio)
    return first[selected[:, 0]], second[selected[:, 1]]


def evaluate(src: Array, dst: Array, truth: Array) -> tuple[Array, float]:
    """Evaluate matches using the Oxford ground truth.

    Args:
        src: Source coordinates.
        dst: Paired target coordinates.
        truth: Reference homography.

    Returns:
        Correctness mask at three pixels and its precision.
    """
    if not len(src):
        return np.zeros(0, bool), 0.0
    errors = stitching.reprojection_errors(src, dst, truth)
    return errors <= 3, stitching.matching_precision(errors, 3)


def benchmark(sequences: Scenes, methods: Sequence[str], ratio: float) -> pd.DataFrame:
    """Compare features with a common estimator and keep failed fits.

    Args:
        sequences: Resized frames and transformation matrices by scene.
        methods: Feature extractors in display order.
        ratio: Common matching threshold.

    Returns:
        Pair-level measurements including time for both feature extractions.
    """
    rows = []
    for scene, frames in tqdm(sequences.items(), desc="Oxford sequences"):
        for method in methods:
            for i, (image, truth) in enumerate(frames):
                start = perf_counter()
                current = extract(image, method)
                if i == 0:
                    reference = current
                    base_time = perf_counter() - start
                    continue
                src, dst = matches(reference, current, ratio)
                try:
                    matrix, _ = cv_fit(src, dst)
                except ValueError:
                    matrix = None
                elapsed = perf_counter() - start + base_time
                mask, precision = evaluate(src, dst, truth)
                if matrix is None:
                    error = np.inf
                else:
                    error = corner_error(matrix, truth, stitching.corners(frames[0][0]))
                rows.append(
                    (
                        scene,
                        i + 1,
                        method,
                        len(src),
                        mask.sum(),
                        precision,
                        error if np.isfinite(error) else np.nan,
                        error <= 5,
                        elapsed * 1000,
                    )
                )
    return pd.DataFrame(
        rows,
        columns=[
            "scene",
            "frame",
            "method",
            "matches",
            "correct",
            "precision",
            "error",
            "success",
            "ms",
        ],
    )


def run_pair(
    first: Array, second: Array, method: str, ratio: float
) -> tuple[Array, stitching.Transform]:
    """Stitch a pair using the selected feature pipeline.

    Args:
        first: Moving image.
        second: Anchor image.
        method: Feature method. Student uses the full student pipeline.
        ratio: Matching threshold.

    Returns:
        Panorama and the homography, matched coordinates and inlier mask.
    """
    if method == "Student":
        return stitching.PanoramaStitcher(ratio).stitch(first, second)
    src, dst = matches(extract(first, method), extract(second, method), ratio)
    matrix, mask = cv_fit(src, dst)
    return stitching.blend([first, second], [matrix, np.eye(3)]), (matrix, src, dst, mask)


def gallery(pairs: Mapping[str, Sequence[Array]], methods: Sequence[str], ratio: float) -> None:
    """Display panoramas and inlier counts for each image pair and method.

    Args:
        pairs: Named image pairs.
        methods: Feature methods to compare.
        ratio: Matching threshold.
    """
    images, titles = [], []
    for label, (first, second) in pairs.items():
        for method in methods:
            try:
                result, (_, src, _, mask) = run_pair(first, second, method, ratio)
                caption = f"{mask.sum()} / {len(src)} inliers"
            except ValueError as exc:
                result, caption = None, str(exc)
            images.append(result)
            titles.append(f"{label} · {method} · {caption}")
    columns = 2 if len(images) == 4 else min(3, len(images))
    show(images, titles, columns=columns)


def stitch_multiple(trio: Sequence[Array], method: str, ratio: float) -> Array:
    """Align the outer photographs to the middle photograph and blend them.

    Args:
        trio: Three RGB images in viewing order.
        method: Feature method for both pairs.
        ratio: Matching threshold.

    Returns:
        Composite image in the central camera frame.
    """
    left, middle, right = trio
    matrices = []
    for outer in (left, right):
        if method == "Student":
            matrix = stitching.PanoramaStitcher(ratio).estimate_transform(outer, middle)[0]
        else:
            src, dst = matches(extract(outer, method), extract(middle, method), ratio)
            matrix, _ = cv_fit(src, dst)
        matrices.append(matrix)
    return stitching.blend(trio, [matrices[0], np.eye(3), matrices[1]])
