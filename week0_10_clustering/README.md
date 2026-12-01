# Week 10: Clustering

Lecture slides: [`ml-basic_lect10_clustering.pdf`](ml-basic_lect10_clustering.pdf)

This week the data come without labels, and we look for groups of points that sit close together and far
from the rest. What counts as close depends on the distance, so the features are scaled first. k-means
lowers the inertia with Lloyd's algorithm and stops in a local minimum that depends on the start;
k-means++ starts and restarts make a bad minimum unlikely. The elbow, the silhouette and the adjusted Rand
index help choose k and check the clusters, and two half moons show a case where the silhouette prefers
the wrong split. Hierarchical clustering builds a tree of merges, and the linkage decides which shapes it
can find. DBSCAN finds clusters of any shape as dense regions and marks the rest as noise, though one
density level cannot fit every cluster.

Interactive pages, the self-check quiz and the classroom quiz: links in the course chat.

## Seminar notebook

| Notebook | Practice | Solved |
| --- | --- | --- |
| Clustering: scaling before k-means, the inertia and the Voronoi cells, Lloyd's steps through scikit-learn, random against k-means++ starts over 100 seeds, the elbow, the silhouette by hand and silhouette plots, accuracy against ARI and the Rand index, the moons where the silhouette prefers the wrong split, dendrograms on twelve points, DBSCAN with core, border and noise points and the k-distance plot, uneven density, six methods on five shapes, the iris flowers; bonus: a Gaussian mixture and HDBSCAN | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/girafe-ai/ml-course/blob/26f_ymls_uz/week0_10_clustering/week0_10_01_clustering.ipynb) | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/girafe-ai/ml-course/blob/26f_ymls_uz/week0_10_clustering/week0_10_01_clustering__completed.ipynb) |
