# Day 6: Boosting & Ensembles

Lecture slides: [`2026_ml_lect006_gradient_boosting`](2026_ml_lect006_gradient_boosting.pdf)

One tree is unstable: a slightly different training set gives a different tree. This lecture builds strong models
out of many trees in many ways. Bagging draws bootstrap samples from the training set, grows a full tree on each
and averages them, which keeps the bias and lowers the variance; the rows a tree never saw give the out-of-bag
error for free. A random forest also lets every split look at a random handful of features, so the trees differ
more. Boosting grows small trees one after another, each fitted to what the model still gets wrong, with a
learning rate and early stopping to keep it from overfitting. The lecture compares one tree, a forest and
boosting on the price of a flat, shows which columns matter through permutation importance, and ends with a
task where logistic regression still wins. Moreover, there are other ways to build ensebmles which are stronger 
than standalone models and in this case we are not bound by using Decision Trees specifically.

## Seminar notebook

| Notebook | Practice | Solved |
| --- | --- | --- |
| Ensembles: the bootstrap by hand, bagging and the out-of-bag error, random forest, boosting step by step, the learning rate and early stopping, permutation importance, ensembles against logistic regression | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/girafe-ai/ml-course/blob/27s_harbour/week0_06_boosting_ensembles/week0_06_boosting_ensembles.ipynb) | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/girafe-ai/ml-course/blob/27s_harbour/week0_06_boosting_ensembles/week0_06_boosting_ensembles.ipynb) |
