# Week 9: Model selection and hyperparameter tuning

Lecture slides: [`ml-basic_lect09_model_selection.pdf`](ml-basic_lect09_model_selection.pdf)

The lecture opens with the mathematics behind last week's SVM. The half-width of the street is one over
the length of w, which turns the widest street into a convex problem. The Lagrangian and the KKT
conditions show why only the support vectors matter, the dual problem shows where kernels enter, and the
slack variables become the hinge loss. The rest of the lecture is about the settings that training does
not choose. Bias and variance show up in validation and learning curves. Grid search, random search,
Bayesian optimisation and successive halving look for good hyperparameters, and nested cross-validation
says how good the result really is. The lecture ends with features, pipelines and leakage.

The self-check quiz and the classroom quiz: links in the course chat.

## Seminar notebook

| Notebook | Practice | Solved |
| --- | --- | --- |
| Model selection: the margin as a projection and rho = 1 / \|w\|, the KKT conditions in a fitted SVM, slack and the hinge loss, bias and variance by simulation, validation and learning curves, grid against random search, Bayesian optimisation by hand, successive halving, nested cross-validation, a new feature for logistic regression, leakage on pure noise, one pipeline for a mixed table; bonus: the dual problem with scipy | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/girafe-ai/ml-course/blob/26f_ymls_uz/week0_09_model_selection/week0_09_01_model_selection.ipynb) | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/girafe-ai/ml-course/blob/26f_ymls_uz/week0_09_model_selection/week0_09_01_model_selection__completed.ipynb) |
