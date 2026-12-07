# Machine Learning Fundamentals: YMLS Uzbekistan, fall 2026

Intro to Machine Learning course for Harbour.Space University. Lecturer and author of the materials:
Iurii Efimov. Credits: Makhmudjon Sodikov for refactored slides and extended practice notebooks.
Materials are in English.

## Program

Theoretical minimum and program for the course can be found using [this link](https://github.com/girafe-ai/ml-course/blob/26s_harbour/ml-course_program.pdf).

## Schedule

| Week | Topic | Materials |
| --- | --- | --- |
| 1 | Intro to ML + k Nearest Neighbors | [week0_01_intro_and_knn](week0_01_intro_and_knn) |
| 2 | MLE & Linear Regression | [week0_02_mle_and_linear_regression](week0_02_mle_and_linear_regression) |
| 3 | Overfitting & Regularization | [week0_03_linreg_and_regularisation](week0_03_linreg_and_regularisation) |
| 4 | Logistic Regression | [week0_04_logistic_regression](week0_04_logistic_regression) |
| 5 | Decision Trees & Forests | [week0_05_decision_trees](week0_05_decision_trees) |
| 6 | Boosting & Other Ensembles | [week0_06_boosting_ensembles](week0_06_boosting_ensembles) |


| Homework | Topic | Deadline | Materials |
| --- | --- | --- | --- |
| Homework 1 | kNN from scratch | 8 December | [assignment01_knn](homeworks/assignment01_knn) |
| Homework 2 | MSE Derivatives | 8 December | [assignment02_derivatives](homeworks/assignment02_derivatives) |
| Lab 01 | ML Pipeline & SVM self-study | 9 December | [assignment01_knn](homeworks/lab01_ml_pipeline) |


## Setup

The notebooks run in Google Colab as they are (use the badges in each week's README). To run them locally:

```bash
git clone -b 27s_harbour https://github.com/girafe-ai/ml-course.git
cd ml-course
poetry install   # Python 3.11, versions pinned in poetry.lock (includes ipykernel)
```

Then choose the Poetry environment as the kernel in VS Code or Jupyter.