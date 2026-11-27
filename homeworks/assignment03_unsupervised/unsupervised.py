"""Homework 3. k-means and PCA from scratch.

YMLS Uzbekistan, Machine Learning Fundamentals, fall 2026. Author: Makhmudjon Sodikov

Fill in every block marked "YOUR CODE HERE" and delete the line "raise NotImplementedError" under it.
The notebook unsupervised_assignment_0_03.ipynb checks every function on small examples.

What you write, in this order:
    1. squared_distances, assign_clusters, update_centers    the two steps of k-means
    2. kmeans_plus_plus                                       the k-means++ initialisation
    3. KMeans._lloyd, KMeans.fit                              Lloyd's loop and the restarts
    4. flip_signs, PCA._fit_svd, PCA.transform, PCA.inverse_transform
    5. power_iteration, PCA._fit_power                        PCA without an SVD

Everything else is written for you: random_init, the parameters, the checks of the input, predict,
fit_predict and transform of KMeans, and fit of PCA. Use NumPy only. The imports from scikit-learn
make your classes work inside Pipeline, GridSearchCV and clone. You may not use any scikit-learn
model in this file, and the power path of PCA may not call np.linalg.eig, eigh or svd.

Notation: X has n rows (the objects) and d columns (the features), k is the number of clusters
or components, and a centre (centroid) is a row of shape (d,).
"""

import numpy as np
from sklearn.base import BaseEstimator, ClusterMixin, TransformerMixin
from sklearn.exceptions import NotFittedError


# ---------------------------------------------------------------- 1. the two steps of k-means (1.5)


def squared_distances(X, centers):
    """Squared Euclidean distances from every row of X to every centre.

    Args:
        X: np.ndarray of shape (n, d).
        centers: np.ndarray of shape (k, d).

    Returns:
        np.ndarray of shape (n, k): entry [i, j] is the sum over the columns of
        (X[i] - centers[j]) ** 2. All entries are >= 0.

    No Python loop over the rows of X: use broadcasting or the identity
    |x - c|^2 = |x|^2 - 2 x.c + |c|^2. Rounding can make the second way return a tiny negative
    number, so clip the result at 0 if you use it.
    """
    # YOUR CODE HERE
    raise NotImplementedError


def assign_clusters(X, centers):
    """The assignment step: every row goes to its nearest centre.

    Args:
        X: np.ndarray of shape (n, d).
        centers: np.ndarray of shape (k, d).

    Returns:
        tuple (labels, sq_dist):
            labels: np.ndarray of shape (n,) of ints from 0 to k - 1, the number of the nearest
                centre of every row. When two centres are equally near, take the one with the
                smaller number (np.argmin does this).
            sq_dist: np.ndarray of shape (n,), the squared distance from every row to its own
                centre. Its sum is the inertia.
    """
    # YOUR CODE HERE
    raise NotImplementedError


def update_centers(X, labels, n_clusters, sq_dist):
    """The update step: the new centre of every cluster is the mean of its rows.

    Args:
        X: np.ndarray of shape (n, d).
        labels: np.ndarray of shape (n,), the cluster of every row, ints from 0 to n_clusters - 1.
        n_clusters: int, the number of clusters k.
        sq_dist: np.ndarray of shape (n,), the squared distance from every row to the centre of
            its cluster, as assign_clusters returns it.

    Returns:
        np.ndarray of shape (n_clusters, d), the new centres. Row j is the mean of X[labels == j].

    An empty cluster (no row has label j) has no mean. Its new centre is the row of X that lies
    farthest from its own centre, the row with the largest sq_dist, so that the cluster gets a
    second chance where the data is served worst. With several empty clusters go through them
    in increasing order of j, and give each the farthest row that no earlier empty cluster took.
    On equal sq_dist the row with the smaller index comes first:
    np.argsort(-sq_dist, kind="stable") lists the rows from the farthest. Do not change X.
    """
    # YOUR CODE HERE
    raise NotImplementedError


# ---------------------------------------------------------------- 2. initialisation (1 point)


def random_init(X, n_clusters, rng):
    """Random initialisation: n_clusters distinct rows of X drawn uniformly.

    Args:
        X: np.ndarray of shape (n, d), n >= n_clusters.
        n_clusters: int.
        rng: np.random.Generator.

    Returns:
        np.ndarray of shape (n_clusters, d), a copy of the drawn rows.
    """
    return X[rng.choice(len(X), size=n_clusters, replace=False)].copy()


def kmeans_plus_plus(X, n_clusters, rng):
    """The k-means++ initialisation.

    The first centre is a row drawn uniformly: X[rng.integers(n)]. Every next centre is a row
    drawn with probability proportional to D(x)^2, the squared distance from the row to the
    nearest centre chosen so far: X[rng.choice(n, p=D2 / D2.sum())]. A row that is already a
    centre has D(x) = 0 and cannot be drawn again. If D2.sum() is 0 (every row coincides with a
    chosen centre), draw the next centre uniformly with rng.integers(n).

    Use rng in exactly this order, so that the same seed gives the same centres as the reference.
    Keep D2 up to date after every new centre with np.minimum instead of recomputing the
    distances to all chosen centres.

    Args:
        X: np.ndarray of shape (n, d), n >= n_clusters.
        n_clusters: int, the number of centres k.
        rng: np.random.Generator.

    Returns:
        np.ndarray of shape (n_clusters, d): the chosen rows, in the order they were drawn, as a
        new array (a change of it must not change X).
    """
    # YOUR CODE HERE
    raise NotImplementedError


# ---------------------------------------------------------------- k-means


class KMeans(ClusterMixin, TransformerMixin, BaseEstimator):
    """k-means clustering with Lloyd's algorithm.

    Parameters:
        n_clusters: int, the number of clusters k.
        init: "k-means++", "random" or an np.ndarray of shape (n_clusters, d) with the initial
            centres. With an array there is one run only and n_init is ignored.
        n_init: int, the number of runs from different initial centres. fit keeps the run with
            the lowest inertia.
        max_iter: int >= 1, the largest number of iterations of one run.
        tol: float >= 0. A run stops after the iteration in which the centres moved by at most
            tol * (the mean variance of the columns of X), measured as the sum of the squared
            shifts of all centres. With tol=0 a run stops when the centres stop moving.
        random_state: int or None, the seed of the generator that every initialisation uses.

    Attributes after fit:
        cluster_centers_: np.ndarray of shape (n_clusters, d).
        labels_: np.ndarray of shape (n,), the cluster of every training row.
        inertia_: float, the sum of the squared distances from the rows to their centres.
        n_iter_: int, the number of iterations of the best run.
    """

    def __init__(
        self,
        n_clusters=8,
        init="k-means++",
        n_init=10,
        max_iter=300,
        tol=1e-4,
        random_state=None,
    ):
        self.n_clusters = n_clusters
        self.init = init
        self.n_init = n_init
        self.max_iter = max_iter
        self.tol = tol
        self.random_state = random_state

    def _init_centers(self, X, rng):
        """The initial centres of one run, shape (n_clusters, d)."""
        if isinstance(self.init, str) and self.init == "k-means++":
            return kmeans_plus_plus(X, self.n_clusters, rng)
        if isinstance(self.init, str) and self.init == "random":
            return random_init(X, self.n_clusters, rng)
        return np.array(self.init, dtype=float)  # a copy of the given centres

    # ------------------------------------------------------------ 3. Lloyd's loop (1.5 points)

    def _lloyd(self, X, centers):
        """One run of Lloyd's algorithm from the given initial centres.

        Args:
            X: np.ndarray of shape (n, d).
            centers: np.ndarray of shape (n_clusters, d), the initial centres. Do not change it.

        Returns:
            tuple (centers, labels, inertia, n_iter):
                centers: np.ndarray of shape (n_clusters, d), the final centres;
                labels: np.ndarray of shape (n,), the nearest final centre of every row;
                inertia: float, the sum of the squared distances to the final centres;
                n_iter: int, the number of iterations made.

        One iteration is the assignment step (assign_clusters) and then the update step
        (update_centers). Let shift be the sum over all centres of the squared distance between
        the old and the new centre. Stop after the iteration where
        shift <= self.tol * np.mean(np.var(X, axis=0)), or after self.max_iter iterations.
        Then make one more assignment step with the final centres: labels and inertia must
        belong to the centres you return.
        """
        # YOUR CODE HERE
        raise NotImplementedError

    def fit(self, X, y=None):
        """Cluster the rows of X.

        Make one generator, rng = np.random.default_rng(self.random_state), for all runs. Make
        self.n_init runs when init is a string and one run when init is an array. Every run takes
        its initial centres from self._init_centers(X, rng) and then calls self._lloyd. Keep the
        run with the lowest inertia: a run replaces the best one so far only if its inertia is
        strictly lower. Store its four results in cluster_centers_, labels_, inertia_ (a float)
        and n_iter_ (an int).

        Args:
            X: array-like of shape (n, d), n >= n_clusters.
            y: ignored, there for scikit-learn.

        Returns:
            self, fitted.
        """
        X = self._check_input(X)
        # YOUR CODE HERE
        raise NotImplementedError
        return self

    # ------------------------------------------------------------ written for you

    def predict(self, X):
        """The nearest centre of every row of X, shape (n,)."""
        X = self._check_fitted_input(X)
        return assign_clusters(X, self.cluster_centers_)[0]

    def fit_predict(self, X, y=None):
        """fit, then labels_."""
        return self.fit(X).labels_

    def transform(self, X):
        """The Euclidean distances (not squared) from every row of X to every centre, (n, k)."""
        X = self._check_fitted_input(X)
        return np.sqrt(squared_distances(X, self.cluster_centers_))

    def score(self, X, y=None):
        """Minus the inertia of X with the fitted centres (larger is better, as in scikit-learn)."""
        X = self._check_fitted_input(X)
        return -float(np.sum(assign_clusters(X, self.cluster_centers_)[1]))

    def _check_input(self, X):
        X = np.asarray(X, dtype=float)
        if X.ndim != 2:
            raise ValueError(f"X must have shape (n_samples, n_features), got {X.shape}")
        if not 1 <= self.n_clusters <= len(X):
            raise ValueError(f"n_clusters must be from 1 to {len(X)}, got {self.n_clusters}")
        if self.max_iter < 1 or self.tol < 0:
            raise ValueError("max_iter must be >= 1 and tol >= 0")
        if isinstance(self.init, str):
            if self.init not in ("k-means++", "random"):
                raise ValueError(f"init must be 'k-means++', 'random' or an array: {self.init!r}")
            if self.n_init < 1:
                raise ValueError(f"n_init must be >= 1, got {self.n_init}")
        elif np.shape(self.init) != (self.n_clusters, X.shape[1]):
            raise ValueError(f"init must have shape ({self.n_clusters}, {X.shape[1]})")
        return X

    def _check_fitted_input(self, X):
        if getattr(self, "cluster_centers_", None) is None:
            raise NotFittedError(f"This {type(self).__name__} is not fitted yet: call fit first")
        X = np.asarray(X, dtype=float)
        if X.ndim != 2 or X.shape[1] != self.cluster_centers_.shape[1]:
            raise ValueError(f"X must have shape (n_samples, {self.cluster_centers_.shape[1]})")
        return X


# ---------------------------------------------------------------- 4. PCA through the SVD (2 points)


def flip_signs(components):
    """The sign convention of the components, the same as in scikit-learn.

    A component v and -v describe the same direction. Pick one: multiply a row by -1 when its
    entry with the largest absolute value is negative. On equal absolute values the first such
    entry decides (np.argmax of the absolute values finds it).

    Args:
        components: np.ndarray of shape (k, d), one component per row.

    Returns:
        np.ndarray of shape (k, d), a new array: every row has its largest absolute entry > 0.
    """
    # YOUR CODE HERE
    raise NotImplementedError


# ---------------------------------------------------------------- 5. power iteration (part, 2 points)


def power_iteration(A, n_iter, tol, rng):
    """The top eigenvalue and eigenvector of a symmetric positive semi-definite matrix.

    Start from v = rng.normal(size=d) divided by its length. Then repeat at most n_iter times:
    w = A @ v, divide w by its length, and if the length of w - v is below tol, take v = w and
    stop; otherwise take v = w and go on. With tol=0 this makes exactly n_iter steps. If A @ v is
    the zero vector, stop and keep v: the eigenvalue is 0.

    Args:
        A: np.ndarray of shape (d, d), symmetric positive semi-definite.
        n_iter: int >= 1, the largest number of steps.
        tol: float >= 0.
        rng: np.random.Generator for the start vector.

    Returns:
        tuple (eigenvalue, eigenvector): a float, the Rayleigh quotient v @ A @ v of the final v,
        and np.ndarray of shape (d,), the final v, of length 1 (with any sign).

    Use only products of A with vectors here: no np.linalg.eig, eigh or svd.
    """
    # YOUR CODE HERE
    raise NotImplementedError


# ---------------------------------------------------------------- PCA


class PCA(TransformerMixin, BaseEstimator):
    """Principal component analysis.

    Parameters:
        n_components: int from 1 to min(n, d), or None for min(n, d) components.
        method: "svd" (np.linalg.svd of the centred data) or "power" (power iteration on the
            covariance matrix with deflation).
        n_iter: int, the largest number of steps of power_iteration for one component.
        tol: float, the tolerance of power_iteration.
        random_state: int or None, the seed of the start vectors of the power method.

    Attributes after fit, with k = n_components_:
        n_components_: int, the number of components k.
        mean_: np.ndarray of shape (d,), the mean of every column of the training X.
        components_: np.ndarray of shape (k, d), the principal directions as rows of length 1,
            orthogonal to each other, from the largest variance to the smallest. Every row has
            its largest absolute entry > 0 (flip_signs).
        explained_variance_: np.ndarray of shape (k,), the variance of the data along every
            component, with n - 1 in the denominator: the eigenvalues of the covariance matrix.
        explained_variance_ratio_: np.ndarray of shape (k,), explained_variance_ divided by the
            total variance of the data (the sum of the variances of all d columns).
        singular_values_: np.ndarray of shape (k,), the singular values of the centred X that
            belong to the components.
    """

    def __init__(self, n_components=None, method="svd", n_iter=1000, tol=1e-10, random_state=0):
        self.n_components = n_components
        self.method = method
        self.n_iter = n_iter
        self.tol = tol
        self.random_state = random_state

    def fit(self, X, y=None):
        """Find the components of X.

        Args:
            X: array-like of shape (n, d), n >= 2.
            y: ignored, there for scikit-learn.

        Returns:
            self, fitted.
        """
        X = np.asarray(X, dtype=float)
        if X.ndim != 2 or len(X) < 2:
            raise ValueError(f"X must have shape (n_samples, n_features) with n >= 2: {X.shape}")
        largest = min(X.shape)
        k = largest if self.n_components is None else self.n_components
        if not 1 <= k <= largest:
            raise ValueError(f"n_components must be from 1 to {largest}, got {self.n_components}")
        if self.method not in ("svd", "power"):
            raise ValueError(f"method must be 'svd' or 'power', got {self.method!r}")
        self.n_components_ = int(k)
        self.mean_ = X.mean(axis=0)
        X_centered = X - self.mean_
        if self.method == "svd":
            self._fit_svd(X_centered, self.n_components_)
        else:
            self._fit_power(X_centered, self.n_components_)
        return self

    def _fit_svd(self, X_centered, n_components):
        """Set components_, explained_variance_, explained_variance_ratio_ and singular_values_.

        Use np.linalg.svd(X_centered, full_matrices=False), which gives X = U S V^T with the
        singular values S in decreasing order. The components are the first n_components rows
        of V^T after flip_signs. With n rows, explained_variance_ is S ** 2 / (n - 1) and the
        total variance is the sum of all S ** 2 divided by n - 1.

        Args:
            X_centered: np.ndarray of shape (n, d), the training rows minus mean_.
            n_components: int, the number of components k.
        """
        # YOUR CODE HERE
        raise NotImplementedError

    def _fit_power(self, X_centered, n_components):
        """The same attributes as _fit_svd, found with power iteration and deflation.

        Let C = X_centered.T @ X_centered / (n - 1), the covariance matrix of shape (d, d).
        Make one generator rng = np.random.default_rng(self.random_state) and repeat
        n_components times: power_iteration(C, self.n_iter, self.tol, rng) gives the top
        eigenvalue lam and its eigenvector v; keep them, then deflate,
        C = C - lam * np.outer(v, v), so that the next top eigenvector is the next component.
        Apply flip_signs to the components. explained_variance_ holds the eigenvalues, the total
        variance is the trace of the first C, and singular_values_ is sqrt(lam * (n - 1)).

        Args:
            X_centered: np.ndarray of shape (n, d), the training rows minus mean_.
            n_components: int, the number of components k.
        """
        # YOUR CODE HERE
        raise NotImplementedError

    def transform(self, X):
        """The coordinates of the rows of X along the components.

        Args:
            X: array-like of shape (m, d), any rows with the d columns of the training data.

        Returns:
            np.ndarray of shape (m, k): (X - mean_) @ components_.T.
        """
        X = self._check_fitted_input(X, self.mean_.shape[0])
        # YOUR CODE HERE
        raise NotImplementedError

    def inverse_transform(self, Z):
        """Rows back in the original space from their coordinates.

        Args:
            Z: array-like of shape (m, k), coordinates as transform returns them.

        Returns:
            np.ndarray of shape (m, d): Z @ components_ + mean_. With k < d this is the
            reconstruction of the rows from k components, the closest point to each row in the
            plane through mean_ spanned by the components.
        """
        Z = self._check_fitted_input(Z, self.n_components_)
        # YOUR CODE HERE
        raise NotImplementedError

    def _check_fitted_input(self, X, n_columns):
        if getattr(self, "components_", None) is None:
            raise NotFittedError(f"This {type(self).__name__} is not fitted yet: call fit first")
        X = np.asarray(X, dtype=float)
        if X.ndim != 2 or X.shape[1] != n_columns:
            raise ValueError(f"the input must have shape (n_samples, {n_columns}), got {X.shape}")
        return X
