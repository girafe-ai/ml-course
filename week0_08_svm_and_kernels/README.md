# Week 8: SVM and kernels

Lecture slides: [`ml-basic_lect08_svm_and_kernels.pdf`](ml-basic_lect08_svm_and_kernels.pdf)

Many lines separate the same two classes. The support vector machine takes the one with the widest street
around it, and that street depends only on the few points on its edges, the support vectors. When the classes
overlap, the soft margin lets points into the street and charges each one the hinge loss; the parameter C sets
the price. When no line works at all, new features can make the classes separable, and a kernel computes the
dot products of those features without building them. The RBF kernel puts a bump on every support vector, and
its width gamma is chosen together with C by cross-validation. The lecture ends with scaling and with seven
models of the course on three datasets, where no model wins everywhere.

Interactive pages, the self-check quiz and the classroom quiz: links in the course chat.

## Seminar notebook

| Notebook | Practice | Solved |
| --- | --- | --- |
| SVM and kernels: the street on four points by hand, the hard margin and its support vectors, the hinge loss and a linear SVM trained with gradient steps, soft margin and C, new features on the circles, the kernel trick and a kernel of our own, gamma and C on the moons with a grid search, scaling, which classifier to choose | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/girafe-ai/ml-course/blob/26f_ymls_uz/week0_08_svm_and_kernels/week0_08_01_svm_and_kernels.ipynb) | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/girafe-ai/ml-course/blob/26f_ymls_uz/week0_08_svm_and_kernels/week0_08_01_svm_and_kernels__completed.ipynb) |
