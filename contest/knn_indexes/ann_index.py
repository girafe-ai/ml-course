"""Nearest neighbour indexes: a brute-force scan, a k-d tree and an Annoy forest.

This is the file you fill in and submit. Everything marked `YOUR CODE HERE` is yours; everything
else is given, and the given code is worth reading before you start — `BaseIndex` is the contract
all three indexes share, and its `_score`, `_score_batch` and `_rerank` are the only sanctioned
way to compute a distance, because each of them maintains the counter you are measured by.

All three metrics score **smaller is better**, so `"ip"` returns the negated inner product. That
is the one deliberate divergence from `faiss`, which returns inner products descending and
distances ascending; one direction means every index here has exactly one code path.

Vectors are stored as float32 and the matrix products run in float32, as they do in every library
of this kind. The consequence is the one `faiss` has too: two vectors a hair apart come out at
distance exactly 0, because that product subtracts two numbers around 1e7 to get one near 0.
"""

from __future__ import annotations

import heapq
import itertools
import time

import numpy as np

METRICS = ("l2", "ip", "cosine")


def normalize_rows(matrix: np.ndarray) -> np.ndarray:
    """Scales every row to unit L2 norm.

    Args:
        matrix: Vectors, shape `(n_rows, dim)`.

    Returns:
        A new array of the same shape and dtype. A zero row is returned unchanged rather than
        divided by zero: it has no direction, and no metric here can rank it meaningfully.
    """
    # YOUR CODE HERE
    raise NotImplementedError


def pairwise_scores(
    queries: np.ndarray,
    vectors: np.ndarray,
    metric: str,
    vector_squared_norms: np.ndarray | None = None,
) -> np.ndarray:
    """Scores every query against every vector, smaller meaning closer.

    Args:
        queries: Query vectors, shape `(n_queries, dim)`.
        vectors: Indexed vectors, shape `(n_vectors, dim)`.
        metric: One of `METRICS` — `"l2"`, `"ip"` or `"cosine"`.
        vector_squared_norms: Optional squared L2 norms of `vectors`, shape `(n_vectors,)`. Only
            `"l2"` reads them. An index knows its vectors before it sees a query, so it computes
            them once at build time; recomputing them here would make every scan three passes over
            the base instead of one, and it is the difference between 1 ms and 40 ms per query on
            a base of 20 000 images.

    Returns:
        A `(n_queries, n_vectors)` float64 matrix of scores.

    Raises:
        ValueError: If `metric` is not one of `METRICS`.
    """
    # YOUR CODE HERE
    raise NotImplementedError


def box_bound(query: np.ndarray, lower: np.ndarray, upper: np.ndarray, metric: str) -> float:
    """Returns the best score any point inside the axis-aligned box could possibly have.

    The bound must be optimistic — never larger than the true best score in the box — or a search
    that prunes on it will discard the subtree holding the answer.

    Args:
        query: One query vector, shape `(dim,)`.
        lower: Per-axis lower corner of the box, shape `(dim,)`.
        upper: Per-axis upper corner of the box, shape `(dim,)`.
        metric: One of `METRICS`.

    Returns:
        The smallest score attainable inside the box.

    Raises:
        ValueError: If `metric` is not one of `METRICS`.
    """
    # YOUR CODE HERE
    raise NotImplementedError


def recall_at_k(found_indices: np.ndarray, true_indices: np.ndarray) -> float:
    """Fraction of the true neighbours that were found, averaged over queries.

    Order does not count: both rows are read as sets, which is the convention every ANN benchmark
    reports.

    Args:
        found_indices: What an index returned, shape `(n_queries, k)`.
        true_indices: The exact neighbours, shape `(n_queries, k)`.

    Returns:
        A number in `[0, 1]`.

    Raises:
        ValueError: If the two arrays disagree in shape.
    """
    # YOUR CODE HERE
    raise NotImplementedError


def relative_distance_error(found_distances: np.ndarray, true_distances: np.ndarray) -> float:
    """How much further away the returned neighbours are, as a mean ratio minus one.

    Positions where the true distance is zero are skipped: the query is its own neighbour there
    and the ratio is undefined.

    Args:
        found_distances: Distances an index returned, shape `(n_queries, k)`.
        true_distances: The exact distances, shape `(n_queries, k)`.

    Returns:
        `0.0` for an exact index, larger the worse the returned neighbours are.

    Raises:
        ValueError: If the two arrays disagree in shape.
    """
    # YOUR CODE HERE
    raise NotImplementedError


class BaseIndex:
    """The API all three indexes share, and the distance counter they are measured by."""

    def __init__(self, dim: int, metric: str = "l2") -> None:
        """Creates an empty index over `dim`-dimensional vectors.

        Args:
            dim: Dimension of the vectors this index will hold.
            metric: One of `METRICS`.

        Raises:
            ValueError: If `metric` is not one of `METRICS`.
        """
        if metric not in METRICS:
            raise ValueError(f"metric must be one of {METRICS}, got {metric!r}")
        self.dim = int(dim)
        self.metric = metric
        self.vectors = np.empty((0, self.dim), dtype=np.float32)
        self.squared_norms = np.empty(0, dtype=np.float64)
        self.distance_computations = 0

    @property
    def ntotal(self) -> int:
        """How many vectors the index holds."""
        return len(self.vectors)

    def add(self, vectors: np.ndarray) -> None:
        """Stores a copy of the vectors and builds the index over them.

        The copy is not a formality. Reference counting would keep the caller's array alive, but
        it would not keep it *unchanged*: an in-place edit after `add` would leave the index
        describing a layout its vectors no longer have, and nothing would report it. `faiss`
        copies into its own memory for the same reason.

        Args:
            vectors: Vectors to index, shape `(n_vectors, dim)`.

        Raises:
            ValueError: If the array is not two-dimensional or its width is not `dim`.
        """
        values = np.asarray(vectors, dtype=np.float32)
        if values.ndim != 2 or values.shape[1] != self.dim:
            raise ValueError(f"expected a (n_vectors, {self.dim}) array, got {values.shape}")
        if self.metric == "cosine":
            values = normalize_rows(values).astype(np.float32)
        self.vectors = np.ascontiguousarray(values, dtype=np.float32)
        self.squared_norms = (self.vectors**2).sum(axis=1, dtype=np.float64)
        self._build()

    def search(self, queries: np.ndarray, n_neighbors: int) -> tuple[np.ndarray, np.ndarray]:
        """Returns the `n_neighbors` best vectors for each query.

        Args:
            queries: Query vectors, shape `(n_queries, dim)`.
            n_neighbors: How many neighbours to return per query.

        Returns:
            `(distances, indices)`, both `(n_queries, n_neighbors)` and sorted by score ascending.
            A row is padded with `inf` and `-1` when the index found fewer candidates than asked
            for, as `faiss` does.

        Raises:
            ValueError: If the query array has the wrong shape or `n_neighbors` is not positive.
        """
        values = np.asarray(queries, dtype=np.float32)
        if values.ndim != 2 or values.shape[1] != self.dim:
            raise ValueError(f"expected a (n_queries, {self.dim}) array, got {values.shape}")
        if n_neighbors < 1:
            raise ValueError(f"n_neighbors must be positive, got {n_neighbors}")
        if self.metric == "cosine":
            values = normalize_rows(values).astype(np.float32)
        return self._search_batch(values, int(n_neighbors))

    def reset(self) -> None:
        """Drops the vectors, whatever was built over them, and the counter."""
        self.vectors = np.empty((0, self.dim), dtype=np.float32)
        self.squared_norms = np.empty(0, dtype=np.float64)
        self.reset_counters()
        self._build()

    def reset_counters(self) -> None:
        """Zeroes `distance_computations`."""
        self.distance_computations = 0

    def memory_bytes(self) -> int:
        """Bytes held by the index: the vectors, their norms, plus what a subclass builds on top."""
        return int(self.vectors.nbytes + self.squared_norms.nbytes)

    def _score(self, query: np.ndarray, candidate_indices: np.ndarray) -> np.ndarray:
        """Scores one query against a subset of the indexed vectors, and counts the work.

        Args:
            query: One query vector, shape `(dim,)`.
            candidate_indices: Positions in `self.vectors` to score.

        Returns:
            The scores, shape `(len(candidate_indices),)`.
        """
        candidates = np.asarray(candidate_indices, dtype=np.int64)
        self.distance_computations += int(candidates.size)
        return pairwise_scores(
            query[None, :], self.vectors[candidates], self.metric, self.squared_norms[candidates]
        )[0]

    def _score_batch(self, queries: np.ndarray) -> np.ndarray:
        """Scores every query against every indexed vector, and counts the work.

        Args:
            queries: Query vectors, shape `(n_queries, dim)`.

        Returns:
            The score matrix, shape `(n_queries, ntotal)`.
        """
        self.distance_computations += len(queries) * self.ntotal
        return pairwise_scores(queries, self.vectors, self.metric, self.squared_norms)

    def _rerank(
        self, query: np.ndarray, candidate_indices: np.ndarray, n_neighbors: int
    ) -> tuple[np.ndarray, np.ndarray]:
        """Scores a candidate set exactly and keeps the best of it.

        Args:
            query: One query vector, shape `(dim,)`.
            candidate_indices: Positions in `self.vectors` to consider.
            n_neighbors: How many to keep.

        Returns:
            `(distances, indices)`, sorted by score ascending, at most `n_neighbors` long.
        """
        candidates = np.asarray(candidate_indices, dtype=np.int64)
        if candidates.size == 0:
            return np.empty(0, dtype=np.float64), np.empty(0, dtype=np.int64)
        scores = self._score(query, candidates)
        keep = min(n_neighbors, candidates.size)
        selected = np.argpartition(scores, keep - 1)[:keep]
        order = selected[np.argsort(scores[selected], kind="stable")]
        return scores[order], candidates[order]

    def _build(self) -> None:
        """Builds whatever structure the index needs over `self.vectors`. Called by `add`."""
        raise NotImplementedError

    def _search_one(self, query: np.ndarray, n_neighbors: int) -> tuple[np.ndarray, np.ndarray]:
        """Answers one query.

        Args:
            query: One query vector, shape `(dim,)`, already normalised when the metric asks for it.
            n_neighbors: How many neighbours to return.

        Returns:
            `(distances, indices)`, sorted by score ascending, at most `n_neighbors` long.
        """
        raise NotImplementedError

    def _search_batch(self, queries: np.ndarray, n_neighbors: int) -> tuple[np.ndarray, np.ndarray]:
        """Answers a batch of queries, one at a time unless a subclass does better.

        Args:
            queries: Query vectors, shape `(n_queries, dim)`.
            n_neighbors: How many neighbours to return per query.

        Returns:
            `(distances, indices)`, both `(n_queries, n_neighbors)`.
        """
        distances = np.full((len(queries), n_neighbors), np.inf, dtype=np.float64)
        indices = np.full((len(queries), n_neighbors), -1, dtype=np.int64)
        for position, query in enumerate(queries):
            found_distances, found_indices = self._search_one(query, n_neighbors)
            width = len(found_indices)
            distances[position, :width] = found_distances
            indices[position, :width] = found_indices
        return distances, indices


class NaiveIndex(BaseIndex):
    """Scores every vector for every query. Exact by construction, and the yardstick."""

    def _build(self) -> None:
        """Nothing to build: the vectors the base class stored are the whole index."""

    def _search_one(self, query: np.ndarray, n_neighbors: int) -> tuple[np.ndarray, np.ndarray]:
        """Reranks the whole base.

        Args:
            query: One query vector, shape `(dim,)`.
            n_neighbors: How many neighbours to return.

        Returns:
            `(distances, indices)`, sorted by score ascending.
        """
        # YOUR CODE HERE
        raise NotImplementedError

    def _search_batch(self, queries: np.ndarray, n_neighbors: int) -> tuple[np.ndarray, np.ndarray]:
        """Scores the whole batch with one matrix product, then selects per row.

        The full score matrix is a single BLAS call running at several GFLOP/s, which is why this
        index is so hard to beat on small bases. `np.argpartition` keeps the selection linear in
        `ntotal`; only the `n_neighbors` selected entries are sorted.

        Args:
            queries: Query vectors, shape `(n_queries, dim)`.
            n_neighbors: How many neighbours to return per query.

        Returns:
            `(distances, indices)`, both `(n_queries, n_neighbors)`.
        """
        # YOUR CODE HERE
        raise NotImplementedError


class KDNode:
    """One node of a k-d tree: its bounding box, and either a split or a bucket of points."""

    def __init__(self, lower: np.ndarray, upper: np.ndarray) -> None:
        """Creates a node covering the box `[lower, upper]`.

        Args:
            lower: Per-axis minimum over the points below this node, shape `(dim,)`.
            upper: Per-axis maximum over the points below this node, shape `(dim,)`.
        """
        self.lower = lower
        self.upper = upper
        self.point_indices: np.ndarray | None = None
        self.axis = -1
        self.threshold = 0.0
        self.left: KDNode | None = None
        self.right: KDNode | None = None


class KDTreeIndex(BaseIndex):
    """One axis-aligned partition of the space, searched best-first with a bounding box."""

    def __init__(
        self, dim: int, metric: str = "l2", leaf_size: int = 32, max_leaves: int | None = None
    ) -> None:
        """Creates an empty k-d tree index.

        Args:
            dim: Dimension of the vectors.
            metric: One of `METRICS`.
            leaf_size: Points at which a node stops splitting and becomes a bucket.
            max_leaves: Stop the search after this many leaves have been scored, whatever the
                bounds say. `None` searches until the bound proves there is nothing left, which
                is exact.
        """
        super().__init__(dim, metric)
        self.leaf_size = int(leaf_size)
        self.max_leaves = max_leaves
        self.root: KDNode | None = None

    def _choose_split(self, point_indices: np.ndarray) -> tuple[int, float]:
        """Picks the axis these points spread widest on, and the median value along it.

        Args:
            point_indices: Positions in `self.vectors` belonging to this node.

        Returns:
            `(axis, threshold)`.
        """
        # YOUR CODE HERE
        raise NotImplementedError

    def _partition(
        self, point_indices: np.ndarray, axis: int, threshold: float
    ) -> tuple[np.ndarray, np.ndarray]:
        """Splits the points at the threshold, `<=` going left.

        Duplicate coordinate values can put every point on one side — with 784 pixel values, a
        median of 0 on a mostly-black axis does exactly that — and a node that keeps all its
        points recurses forever. When the split is degenerate the points are halved by their
        value along the axis instead.

        Args:
            point_indices: Positions in `self.vectors` belonging to this node.
            axis: The coordinate to split on.
            threshold: The value to split at.

        Returns:
            `(left_indices, right_indices)`, neither of them empty.
        """
        # YOUR CODE HERE
        raise NotImplementedError

    def _build_node(self, point_indices: np.ndarray) -> KDNode:
        """Builds the subtree holding these points.

        The box is measured from the points the node actually contains rather than inherited from
        the parent's split, which would be looser and prune less.

        Args:
            point_indices: Positions in `self.vectors` belonging to this node.

        Returns:
            A leaf when there are at most `leaf_size` points, otherwise an internal node.
        """
        # YOUR CODE HERE
        raise NotImplementedError

    def _build(self) -> None:
        """Builds the tree over every indexed vector."""
        # YOUR CODE HERE
        raise NotImplementedError

    def memory_bytes(self) -> int:
        """The vectors, plus every node's bounding box and every leaf's index array."""
        # YOUR CODE HERE
        raise NotImplementedError

    def _search_one(self, query: np.ndarray, n_neighbors: int) -> tuple[np.ndarray, np.ndarray]:
        """Best-first search: the most promising box first, and stop when it cannot help.

        Two heaps. `node_heap` is a min-heap of `(bound, tiebreak, node)`, so the box that could
        hold the best point is always popped first. `results` is a max-heap of `(-score, index)`,
        so `results[0]` is the *worst* neighbour kept so far — the value every bound is compared
        against, and the one `heapq.heappushpop` evicts.

        Args:
            query: One query vector, shape `(dim,)`.
            n_neighbors: How many neighbours to return.

        Returns:
            `(distances, indices)`, sorted by score ascending.
        """
        # YOUR CODE HERE
        raise NotImplementedError


class AnnoyNode:
    """One node of a random-projection tree: a splitting plane, or a bucket of points."""

    def __init__(self) -> None:
        """Creates an empty node; `_build_node` fills in either the plane or the points."""
        self.normal: np.ndarray | None = None
        self.offset = 0.0
        self.point_indices: np.ndarray | None = None
        self.left: AnnoyNode | None = None
        self.right: AnnoyNode | None = None


class AnnoyIndex(BaseIndex):
    """A forest of random-projection trees, searched together under one candidate budget."""

    SPLIT_ATTEMPTS = 3

    def __init__(
        self,
        dim: int,
        metric: str = "l2",
        n_trees: int = 10,
        leaf_size: int = 32,
        search_k: int | None = None,
        random_state: int = 0,
    ) -> None:
        """Creates an empty forest.

        Args:
            dim: Dimension of the vectors.
            metric: One of `METRICS`.
            n_trees: How many trees to build. More trees mean a higher recall ceiling, a longer
                build and more memory.
            leaf_size: Points at which a node stops splitting and becomes a bucket.
            search_k: Candidate budget per query. `None` means `n_trees * n_neighbors`, the
                default real Annoy uses. It is read at search time, so a sweep can change it
                without rebuilding.
            random_state: Seeds the per-tree generators, so a build is reproducible.
        """
        super().__init__(dim, metric)
        self.n_trees = int(n_trees)
        self.leaf_size = int(leaf_size)
        self.search_k = search_k
        self.random_state = int(random_state)
        self.roots: list[AnnoyNode] = []

    def _sample_split(
        self, point_indices: np.ndarray, rng: np.random.Generator
    ) -> tuple[np.ndarray, float]:
        """Draws two points and returns the plane that bisects them.

        The normal is scaled to unit length so that a margin is a true distance to the plane.
        That matters because one heap serves the whole forest: margins measured at different
        nodes, in different trees, are compared against each other.

        Args:
            point_indices: Positions in `self.vectors` belonging to this node.
            rng: The tree's own generator.

        Returns:
            `(normal, offset)`: a unit normal stored as float32 — a forest keeps one per internal
            node, and that is where its memory goes — and the plane's offset along it.
        """
        # YOUR CODE HERE
        raise NotImplementedError

    @staticmethod
    def _margins(vectors: np.ndarray, normal: np.ndarray, offset: float) -> np.ndarray:
        """Signed distance from each vector to the plane.

        The sign routes a point to a child; the magnitude says how far from the plane it fell,
        which is how confident that routing was.

        Args:
            vectors: Vectors to place, shape `(n_vectors, dim)`.
            normal: The plane's unit normal, shape `(dim,)`.
            offset: The plane's offset along the normal.

        Returns:
            The margins, shape `(n_vectors,)`. Positive is the `left` side.
        """
        # YOUR CODE HERE
        raise NotImplementedError

    def _build_node(self, point_indices: np.ndarray, rng: np.random.Generator) -> AnnoyNode:
        """Builds the subtree holding these points.

        A draw can be degenerate — two identical points, or a plane every point falls the same
        side of — so it is retried a few times and then given up on, leaving a leaf larger than
        `leaf_size`. Giving up is correct: those points are indistinguishable to this tree, and
        another tree in the forest will draw a different pair.

        Args:
            point_indices: Positions in `self.vectors` belonging to this node.
            rng: The tree's own generator.

        Returns:
            A leaf when there are at most `leaf_size` points or no usable split, otherwise an
            internal node.
        """
        # YOUR CODE HERE
        raise NotImplementedError

    def _build(self) -> None:
        """Builds `n_trees` trees, each from its own generator derived from `random_state`."""
        # YOUR CODE HERE
        raise NotImplementedError

    def memory_bytes(self) -> int:
        """The vectors, plus every node's normal and every leaf's index array."""
        # YOUR CODE HERE
        raise NotImplementedError

    def _collect_candidates(self, query: np.ndarray, budget: int) -> np.ndarray:
        """Walks every tree at once, nearest routing first, until the budget is spent.

        One heap for the whole forest is the point of the data structure. The key is how far the
        query had to stray from the routing it would have taken: the correct child inherits the
        parent's key, and the wrong one is penalised by its margin. Budget is therefore spent
        where it buys the most — a tree that routed the query confidently is followed deeper than
        one that split it down the middle.

        Args:
            query: One query vector, shape `(dim,)`.
            budget: Stop once this many candidates have been collected.

        Returns:
            The candidate positions, deduplicated — the trees overlap heavily near the query.
        """
        # YOUR CODE HERE
        raise NotImplementedError

    def _search_one(self, query: np.ndarray, n_neighbors: int) -> tuple[np.ndarray, np.ndarray]:
        """Collects candidates from the forest, then scores that set exactly.

        Args:
            query: One query vector, shape `(dim,)`.
            n_neighbors: How many neighbours to return.

        Returns:
            `(distances, indices)`, sorted by score ascending.
        """
        # YOUR CODE HERE
        raise NotImplementedError


def benchmark(
    index: BaseIndex,
    vectors: np.ndarray,
    queries: np.ndarray,
    true_indices: np.ndarray,
    true_distances: np.ndarray,
    n_neighbors: int,
) -> dict[str, float]:
    """Builds an index over the vectors and measures what it costs and what it returns.

    Queries are issued one at a time on purpose: that is how a serving system sees them, and it is
    the only measurement under which a batched matrix product and a Python tree traversal are
    compared fairly.

    Args:
        index: An index, empty or not — it is reset first.
        vectors: The base to index, shape `(n_vectors, dim)`.
        queries: The queries to run, shape `(n_queries, dim)`.
        true_indices: Exact neighbours of those queries, shape `(n_queries, n_neighbors)`.
        true_distances: Exact distances, shape `(n_queries, n_neighbors)`.
        n_neighbors: How many neighbours to ask for.

    Returns:
        One row of the comparison table, keyed by `build_s`, `query_ms_mean`, `query_ms_p95`,
        `qps`, `recall`, `rel_err`, `scored_per_query` and `index_mb`.
    """
    index.reset()
    start = time.perf_counter()
    index.add(vectors)
    build_s = time.perf_counter() - start

    index.reset_counters()
    found_distances = np.empty((len(queries), n_neighbors), dtype=np.float64)
    found_indices = np.empty((len(queries), n_neighbors), dtype=np.int64)
    latencies = np.empty(len(queries), dtype=np.float64)
    for position, query in enumerate(queries):
        start = time.perf_counter()
        distances, indices = index.search(query[None, :], n_neighbors)
        latencies[position] = time.perf_counter() - start
        found_distances[position], found_indices[position] = distances[0], indices[0]

    query_ms_mean = float(latencies.mean() * 1000.0)
    return {
        "build_s": build_s,
        "query_ms_mean": query_ms_mean,
        "query_ms_p95": float(np.percentile(latencies, 95) * 1000.0),
        "qps": 1000.0 / query_ms_mean,
        "recall": recall_at_k(found_indices, true_indices),
        "rel_err": relative_distance_error(found_distances, true_distances),
        "scored_per_query": index.distance_computations / len(queries),
        "index_mb": index.memory_bytes() / 1e6,
    }
