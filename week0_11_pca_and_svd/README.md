# Week 11: PCA and SVD

Lecture slides: [`ml-basic_lect11_pca_and_svd.pdf`](ml-basic_lect11_pca_and_svd.pdf)

Many features often come from a few causes. PCA centres the data and finds the directions along which
they vary most: the eigenvectors of the covariance matrix, which the SVD of the centred data gives
directly. A direction that keeps more variance loses less in squared distance, so the first components
also rebuild the data best. The explained variance, the reconstruction error and cross-validation help
choose how many components to keep. Features in different units need scaling first, and PCA never sees
the labels, so a direction with little variance can still carry the class. For pictures of curved data,
t-SNE and UMAP draw maps that keep the neighbours of every point.

Interactive pages, the self-check quiz and the classroom quiz: links in the course chat.

## Seminar notebook

| Notebook | Practice | Solved |
| --- | --- | --- |
| PCA and SVD: variance along a direction and the best direction on a cloud, PCA on four points by hand, kept plus lost variance, scores and reconstruction, what the components of synthetic faces follow, singular values and LSA on six short documents, explained variance and the number of components, reconstruction error and denoising, scaling on the breast cancer data, PCA in a pipeline with k chosen by cross-validation, a case where PCA loses the label and LDA keeps it, the S-curve mapped by PCA, Isomap, t-SNE and UMAP, new points on a map; bonus: t-SNE on the faces | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/girafe-ai/ml-course/blob/26f_ymls_uz/week0_11_pca_and_svd/week0_11_01_pca_and_svd.ipynb) | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/girafe-ai/ml-course/blob/26f_ymls_uz/week0_11_pca_and_svd/week0_11_01_pca_and_svd__completed.ipynb) |
