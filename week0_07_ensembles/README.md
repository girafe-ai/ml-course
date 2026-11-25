# Week 7: Ensembles

Lecture slides: [`ml-basic_lect07_ensembles.pdf`](ml-basic_lect07_ensembles.pdf)

One tree is unstable: a slightly different training set gives a different tree. This lecture builds strong models
out of many trees in two ways. Bagging draws bootstrap samples from the training set, grows a full tree on each
and averages them, which keeps the bias and lowers the variance; the rows a tree never saw give the out-of-bag
error for free. A random forest also lets every split look at a random handful of features, so the trees differ
more. Boosting grows small trees one after another, each fitted to what the model still gets wrong, with a
learning rate and early stopping to keep it from overfitting. The lecture compares one tree, a forest and
boosting on the price of a flat, shows which columns matter through permutation importance, and ends with a
task where logistic regression still wins.

Interactive pages, the self-check quiz and the classroom quiz: links in the course chat.

## Seminar notebook

| Notebook | Practice | Solved |
| --- | --- | --- |
| Ensembles: the bootstrap by hand, bagging and the out-of-bag error, random forest, boosting step by step, the learning rate and early stopping, permutation importance, ensembles against logistic regression | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/girafe-ai/ml-course/blob/26f_ymls_uz/week0_07_ensembles/week0_07_01_ensembles.ipynb) | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/girafe-ai/ml-course/blob/26f_ymls_uz/week0_07_ensembles/week0_07_01_ensembles__completed.ipynb) |
