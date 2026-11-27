"""Homework 2. A decision tree from scratch.

YMLS Uzbekistan, Machine Learning Fundamentals, fall 2026. Author: Makhmudjon Sodikov

Fill in every block marked "YOUR CODE HERE" and delete the line "raise NotImplementedError" under it.
The notebook decision_tree_assignment_0_02.ipynb checks every function on small examples.

What you write, in this order:
    1. gini, entropy, variance, mad_median     the impurity criteria
    2. split, information_gain                  one question and its gain
    3. best_split                               the best question for a group of rows
    4. DecisionTree._grow, TreeClassifier._leaf_value, TreeRegressor._leaf_value
    5. DecisionTree._leaf_for, TreeClassifier.predict_proba, TreeClassifier.predict,
       TreeRegressor.predict

Everything else is written for you: the class Node, fit, the parameters and the helpers at the end
of DecisionTree. Use NumPy only. The imports from scikit-learn make your trees work inside
GridSearchCV and cross_val_score. You may not use any scikit-learn model in this file.
"""

import numpy as np
from sklearn.base import BaseEstimator, ClassifierMixin, RegressorMixin
from sklearn.exceptions import NotFittedError


# ---------------------------------------------------------------- 1. impurity criteria (1.5 points)


def gini(y):
    """Gini impurity of a group of class labels.

    Args:
        y: np.ndarray of shape (n,), n >= 1, the class labels of the group as non-negative
            integers. The labels need not start at 0 or be consecutive.

    Returns:
        float: 1 - sum_k p_k ** 2, where p_k is the share of class k in y. It is 0.0 when all
        labels are equal.
    """
    # YOUR CODE HERE
    raise NotImplementedError


def entropy(y):
    """Entropy of a group of class labels, in bits.

    Args:
        y: np.ndarray of shape (n,), n >= 1, class labels as in gini.

    Returns:
        float: -sum_k p_k * log2(p_k) over the classes present in y. It is 0.0 when all labels are
        equal. A class that is absent from y adds nothing, so log2(0) must never enter the sum.
    """
    # YOUR CODE HERE
    raise NotImplementedError


def variance(y):
    """Variance of a group of real-valued targets.

    Args:
        y: np.ndarray of shape (n,), n >= 1, the targets of the group.

    Returns:
        float: the mean of (y_i - mean(y)) ** 2. Divide by n, as np.var does with its default
        ddof=0. This is the mean squared error of the best constant prediction, the mean.
    """
    # YOUR CODE HERE
    raise NotImplementedError


def mad_median(y):
    """Mean absolute deviation from the median of a group of real-valued targets.

    Args:
        y: np.ndarray of shape (n,), n >= 1, the targets of the group.

    Returns:
        float: the mean of |y_i - median(y)|. For an even n the median is the mean of the two
        middle values, as in np.median. This is the mean absolute error of the best constant
        prediction, the median.
    """
    # YOUR CODE HERE
    raise NotImplementedError


CRITERIA = {"gini": gini, "entropy": entropy, "variance": variance, "mad_median": mad_median}


# ---------------------------------------------------------------- 2. one question (1 point)


def split(X, y, feature, threshold):
    """Split a group of rows by the question "X[:, feature] <= threshold".

    Args:
        X: np.ndarray of shape (n, d), the features of the group.
        y: np.ndarray of shape (n,), the targets of the group.
        feature: int, the column the question asks about.
        threshold: float.

    Returns:
        tuple (X_left, y_left, X_right, y_right). The left part holds the rows that answer yes,
        X[:, feature] <= threshold, and the right part holds the other rows. Both parts keep the
        rows in their original order. X_left has shape (n_left, d) and y_left has shape (n_left,),
        the right part likewise, and n_left + n_right = n. A part may be empty.
    """
    # YOUR CODE HERE
    raise NotImplementedError


def information_gain(y, y_left, y_right, criterion):
    """The gain of a split: the impurity of a group minus the weighted impurity of its parts.

    Args:
        y: np.ndarray of shape (n,), the targets of the group before the split.
        y_left: np.ndarray of shape (n_left,), the targets of the left part, n_left >= 1.
        y_right: np.ndarray of shape (n_right,), the targets of the right part, n_right >= 1,
            with n_left + n_right = n.
        criterion: a function such as gini that takes an array of targets and returns a float.

    Returns:
        float: criterion(y) - (n_left * criterion(y_left) + n_right * criterion(y_right)) / n.
    """
    # YOUR CODE HERE
    raise NotImplementedError


# ---------------------------------------------------------------- 3. the best question (2 points)


def best_split(X, y, criterion, feature_indices=None):
    """Find the question "X[:, feature] <= threshold" with the largest information gain.

    The candidate thresholds of a column are the midpoints between its consecutive distinct
    values: for the sorted distinct values v_1 < v_2 < ... < v_m of the column they are
    (v_1 + v_2) / 2, (v_2 + v_3) / 2, ..., (v_{m-1} + v_m) / 2. A column with one distinct value
    has no thresholds.

    Scan the columns in the order of feature_indices and the thresholds of a column from the
    smallest to the largest. A question replaces the best one found so far only if its gain is
    strictly larger, so of several equally good questions you keep the first one. A question with
    zero gain is still a valid question.

    Args:
        X: np.ndarray of shape (n, d), the rows of the group.
        y: np.ndarray of shape (n,), their targets.
        criterion: a function such as gini.
        feature_indices: a sequence of column numbers to search, or None for all columns
            0, 1, ..., d - 1.

    Returns:
        tuple (feature, threshold, gain) of an int, a float and a float: the best question and
        its information gain. None when no column in feature_indices has two distinct values.

    Speed: a loop over the columns and a loop over their thresholds is fine, but do not build a
    new mask for every threshold. Sort each column once with np.argsort. The rows to the left of
    the i-th position in the sorted order are the first i rows, so the two parts are the slices
    y_sorted[:i] and y_sorted[i:].
    """
    # YOUR CODE HERE
    raise NotImplementedError


# ---------------------------------------------------------------- the tree


class Node:
    """One node of a fitted tree.

    A leaf has feature None. An inner node asks "x[feature] <= threshold": the rows that answer
    yes go to left and the other rows go to right.

    Attributes:
        value: what the node predicts. For TreeClassifier an np.ndarray of shape (n_classes,)
            with the share of every class among the training rows of the node, for TreeRegressor
            a float.
        n_samples: int, the number of training rows that reached the node.
        feature: int or None, the column of the question.
        threshold: float or None, the threshold of the question.
        left, right: Node or None, the children.
    """

    def __init__(self, value, n_samples, feature=None, threshold=None, left=None, right=None):
        self.value = value
        self.n_samples = n_samples
        self.feature = feature
        self.threshold = threshold
        self.left = left
        self.right = right

    @property
    def is_leaf(self):
        return self.feature is None

    def __repr__(self):
        if self.is_leaf:
            return f"Node(leaf, n_samples={self.n_samples}, value={self.value})"
        return (
            f"Node(x[{self.feature}] <= {self.threshold}, n_samples={self.n_samples}, "
            f"value={self.value})"
        )


def _resolve_max_features(max_features, n_features):
    """The number of columns that one node searches."""
    if max_features is None:
        return n_features
    if isinstance(max_features, str):
        if max_features == "sqrt":
            return max(1, int(np.sqrt(n_features)))
        if max_features == "log2":
            return max(1, int(np.log2(n_features)))
    elif isinstance(max_features, (int, np.integer)) and not isinstance(max_features, bool):
        if 1 <= max_features <= n_features:
            return int(max_features)
    elif isinstance(max_features, (float, np.floating)) and 0 < max_features <= 1:
        return max(1, int(max_features * n_features))
    raise ValueError(
        "max_features must be None, 'sqrt', 'log2', an int from 1 to the number of features "
        f"or a float in (0, 1], got {max_features!r}"
    )


class DecisionTree(BaseEstimator):
    """What TreeClassifier and TreeRegressor share. Create one of those two, not this class."""

    _criteria = ()  # the criterion names a kind of tree accepts

    def fit(self, X, y):
        """Grow the tree on the training rows.

        Args:
            X: array-like of shape (n_samples, n_features).
            y: array-like of shape (n_samples,), class labels or real targets.

        Returns:
            self, fitted: root_ holds the tree.
        """
        X = np.asarray(X, dtype=float)
        y = np.asarray(y)
        if X.ndim != 2 or y.ndim != 1 or len(X) != len(y) or len(y) == 0:
            raise ValueError("X must have shape (n_samples, n_features), y shape (n_samples,)")
        if self.criterion not in self._criteria:
            raise ValueError(f"criterion must be one of {self._criteria}, got {self.criterion!r}")
        if self.max_depth is not None and self.max_depth < 0:
            raise ValueError(f"max_depth must be None or >= 0, got {self.max_depth}")
        if self.min_samples_split < 2:
            raise ValueError(f"min_samples_split must be >= 2, got {self.min_samples_split}")
        self._criterion = CRITERIA[self.criterion]
        self.n_features_in_ = X.shape[1]
        self.max_features_ = _resolve_max_features(self.max_features, self.n_features_in_)
        self._rng = np.random.default_rng(self.random_state)
        y = self._encode_target(y)
        self.root_ = self._grow(X, y, depth=0)
        return self

    # ------------------------------------------------------------ 4. growing the tree (2 points)

    def _grow(self, X, y, depth):
        """Grow the subtree for the rows that reach one node.

        Args:
            X: np.ndarray of shape (n, d), the rows of the node, n >= 1.
            y: np.ndarray of shape (n,), their targets. For a classifier these are the class
                numbers 0, 1, ..., n_classes_ - 1 that fit made from the labels.
            depth: int, the depth of the node. The root has depth 0.

        Returns:
            Node: the node for these rows with its whole subtree.

        Every node, inner nodes too, gets value=self._leaf_value(y) and n_samples=len(y).
        The node is a leaf (feature None) when
            1. self.max_depth is not None and depth >= self.max_depth, or
            2. len(y) < self.min_samples_split, or
            3. the node is pure: all values in y are equal, or
            4. best_split(X, y, self._criterion, self._candidate_features()) returns None.
        Check rules 1 to 3 first, so that a node they stop draws no candidate features.
        Otherwise the node asks the question (feature, threshold) found by best_split. Split the
        rows with split, grow the left part (the rows that answer yes) and then the right part
        at depth + 1, and store the question and both children in the node.
        """
        # YOUR CODE HERE
        raise NotImplementedError

    def _leaf_value(self, y):
        raise NotImplementedError("TreeClassifier and TreeRegressor define _leaf_value")

    # ------------------------------------------------------------ 5. predictions (1.5 points)

    def _leaf_for(self, x):
        """Follow one row from the root down to its leaf.

        Args:
            x: np.ndarray of shape (n_features,), one row.

        Returns:
            Node: the leaf where x lands. At every inner node go to node.left when
            x[node.feature] <= node.threshold and to node.right otherwise.
        """
        # YOUR CODE HERE
        raise NotImplementedError

    # ------------------------------------------------------------ helpers, written for you

    def _encode_target(self, y):
        raise NotImplementedError

    def _candidate_features(self):
        """The columns one node searches.

        Returns:
            np.ndarray of shape (k,) with distinct column numbers in increasing order: all
            columns 0, 1, ..., d - 1 when max_features is None, otherwise k columns drawn at
            random for this node, with k given by max_features.
        """
        d = self.n_features_in_
        if self.max_features_ >= d:
            return np.arange(d)
        return np.sort(self._rng.choice(d, size=self.max_features_, replace=False))

    def _check_fitted(self):
        if getattr(self, "root_", None) is None:
            raise NotFittedError(f"This {type(self).__name__} is not fitted yet: call fit first")

    def _check_X(self, X):
        """Check that the tree is fitted and return X as a float array of shape (n, n_features)."""
        self._check_fitted()
        X = np.asarray(X, dtype=float)
        if X.ndim != 2 or X.shape[1] != self.n_features_in_:
            raise ValueError(f"X must have shape (n_samples, {self.n_features_in_})")
        return X

    def get_depth(self):
        """The number of questions on the longest path from the root to a leaf."""

        def depth(node):
            return 0 if node.is_leaf else 1 + max(depth(node.left), depth(node.right))

        self._check_fitted()
        return depth(self.root_)

    def get_n_leaves(self):
        """The number of leaves of the fitted tree."""

        def leaves(node):
            return 1 if node.is_leaf else leaves(node.left) + leaves(node.right)

        self._check_fitted()
        return leaves(self.root_)

    def to_text(self, feature_names=None, decimals=3):
        """The fitted tree as indented text, one line for every question and every leaf."""
        self._check_fitted()
        names = feature_names or [f"x[{j}]" for j in range(self.n_features_in_)]
        lines = []

        def leaf_text(node):
            if hasattr(self, "classes_"):
                shares = " ".join(f"{share:.2f}" for share in node.value)
                label = self.classes_[int(np.argmax(node.value))]
                return f"class {label}, shares [{shares}]"
            return f"{node.value:.{decimals}f}"

        def walk(node, indent):
            if node.is_leaf:
                lines.append(f"{indent}|--- leaf (n={node.n_samples}): {leaf_text(node)}")
                return
            name, t = names[node.feature], round(node.threshold, decimals)
            lines.append(f"{indent}|--- {name} <= {t}")
            walk(node.left, indent + "|   ")
            lines.append(f"{indent}|--- {name} >  {t}")
            walk(node.right, indent + "|   ")

        walk(self.root_, "")
        return "\n".join(lines)


class TreeClassifier(ClassifierMixin, DecisionTree):
    """A classification tree.

    Args:
        criterion: "gini" or "entropy".
        max_depth: int or None. The root has depth 0, so max_depth=1 allows one question.
            None means no limit.
        min_samples_split: int >= 2. A node with fewer rows becomes a leaf.
        max_features: None, "sqrt", "log2", an int k or a float share of the columns: how many
            columns every node searches, drawn at random for each node. None searches all of
            them. The bonus uses it.
        random_state: None or int, the seed for drawing the columns.

    Attributes after fit:
        classes_: np.ndarray of shape (n_classes,), the sorted distinct labels of y.
        n_classes_: int, the number of classes.
        n_features_in_: int, the number of columns of X.
        root_: Node. The value of every node is an np.ndarray of shape (n_classes_,) with the
            class shares in the order of classes_.
    """

    _criteria = ("gini", "entropy")

    def __init__(
        self,
        criterion="gini",
        max_depth=None,
        min_samples_split=2,
        max_features=None,
        random_state=None,
    ):
        self.criterion = criterion
        self.max_depth = max_depth
        self.min_samples_split = min_samples_split
        self.max_features = max_features
        self.random_state = random_state

    def _encode_target(self, y):
        """Remember the labels in classes_ and return y as class numbers 0, ..., n_classes_ - 1."""
        self.classes_, codes = np.unique(y, return_inverse=True)
        self.n_classes_ = len(self.classes_)
        return codes.reshape(-1)

    def _leaf_value(self, y):
        """The value of a node of a classifier: the share of every class among its rows.

        Args:
            y: np.ndarray of shape (n,), n >= 1, class numbers from 0 to self.n_classes_ - 1.

        Returns:
            np.ndarray of shape (self.n_classes_,) of floats that sum to 1. Entry k is the share
            of class k in y, and 0.0 for a class that is absent from y.
        """
        # YOUR CODE HERE
        raise NotImplementedError

    def predict_proba(self, X):
        """Class probabilities: the class shares in the leaf of every row.

        Args:
            X: array-like of shape (n_samples, n_features). Start with X = self._check_X(X).

        Returns:
            np.ndarray of shape (n_samples, n_classes_). Row i is the value of the leaf where
            X[i] lands, so its columns follow the order of self.classes_.
        """
        # YOUR CODE HERE
        raise NotImplementedError

    def predict(self, X):
        """Class labels.

        Args:
            X: array-like of shape (n_samples, n_features).

        Returns:
            np.ndarray of shape (n_samples,): for every row the label from self.classes_ with
            the largest probability. When two classes share the largest probability take the
            first of them in classes_, as np.argmax does.
        """
        # YOUR CODE HERE
        raise NotImplementedError


class TreeRegressor(RegressorMixin, DecisionTree):
    """A regression tree.

    Args:
        criterion: "variance" (the leaves predict the mean) or "mad_median" (the leaves predict
            the median).
        max_depth, min_samples_split, max_features, random_state: as in TreeClassifier.

    Attributes after fit:
        n_features_in_: int, the number of columns of X.
        root_: Node. The value of every node is a float.
    """

    _criteria = ("variance", "mad_median")

    def __init__(
        self,
        criterion="variance",
        max_depth=None,
        min_samples_split=2,
        max_features=None,
        random_state=None,
    ):
        self.criterion = criterion
        self.max_depth = max_depth
        self.min_samples_split = min_samples_split
        self.max_features = max_features
        self.random_state = random_state

    def _encode_target(self, y):
        """Return the targets as floats."""
        return y.astype(float)

    def _leaf_value(self, y):
        """The value of a node of a regressor.

        Args:
            y: np.ndarray of shape (n,), n >= 1, the targets of the node.

        Returns:
            float: the mean of y when self.criterion is "variance" and the median of y when it
            is "mad_median". These constants give the smallest squared error and the smallest
            absolute error on the rows of the node.
        """
        # YOUR CODE HERE
        raise NotImplementedError

    def predict(self, X):
        """Predicted targets.

        Args:
            X: array-like of shape (n_samples, n_features). Start with X = self._check_X(X).

        Returns:
            np.ndarray of shape (n_samples,) of floats: the value of the leaf where each row
            lands.
        """
        # YOUR CODE HERE
        raise NotImplementedError
