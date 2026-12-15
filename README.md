# Intro to Machine Learning: Harbour Space, spring 2027.

Intro to Machine Learning course for Harbour.Space University. Lecturer and author of the materials:
Iurii Efimov. Credits: Makhmudjon Sodikov for refactored slides and extended practice notebooks.
Materials are in English.

## Program

Theoretical minimum and program for the course can be found using [this link](https://github.com/girafe-ai/ml-course/blob/26s_harbour/ml-course_program.pdf).

## Schedule

| Day | Topic | Materials |
| --- | --- | --- |
| 01 | Intro to ML + k Nearest Neighbors | [week0_01_intro_and_knn](week0_01_intro_and_knn) |
| 02 | MLE & Linear Regression | [week0_02_mle_and_linear_regression](week0_02_mle_and_linear_regression) |
| 03 | Overfitting & Regularization | [week0_03_linreg_and_regularisation](week0_03_linreg_and_regularisation) |
| 04 | Logistic Regression | [week0_04_logistic_regression](week0_04_logistic_regression) |
| 05 | Decision Trees & Forests | [week0_05_decision_trees](week0_05_decision_trees) |
| 06 | Boosting & Other Ensembles | [week0_06_boosting_ensembles](week0_06_boosting_ensembles) |
| 07 | Boosting & Other Ensembles | [week0_07_hyperopt_features](week0_07_hyperopt_features) |
| 08 |	Midterm test | 	Revise Theoretical minimum Q1-Q23 from [program](https://github.com/girafe-ai/ml-course/blob/26s_harbour/ml-course_program.pdf) |
| 09 | Intro to DL | [week0_09_intro_to_dl](week0_09_intro_to_dl)|
| 10 | CNNs and Image Processing | [week0_10_cnns](week0_10_cnns)|
| 11 | Optimizers & Regularization | [week0_11_optimizers_and_regularization](week0_11_optimizers_and_regularization)|
| 12 | RNN and Language Modeling | [week0_12_rnn_language_modeling](week0_12_rnn_language_modeling) |
| 13 | Embeddings + Project Presentations |  |
| 14 | Practical Session | - |
| 15 | Final Exam | - Revise all Theoretical minimum Q from [program](https://github.com/girafe-ai/ml-course/blob/26s_harbour/ml-course_program.pdf) |

| Homework | Topic | Deadline | Materials |
| --- | --- | --- | --- |
| Homework 1 | kNN from scratch | 8 December | [assignment01_knn](homeworks/assignment01_knn) |
| Homework 2 | MSE Derivatives | 8 December | [assignment02_derivatives](homeworks/assignment02_derivatives) |
| Lab 01 | ML Pipeline & SVM self-study | 16 December | [assignment01_knn](homeworks/lab01_ml_pipeline) |
| Homework 3 | NNs and MNIST | 9 December | [assignment04_mnist](homeworks/assignment04_mnist) |
| Homework 4 | FMNIST overfitting & fix | 16 December | [assignment05_fmnist](homeworks/assignment05_fmnist) |


## Setup

The notebooks run in Google Colab as they are (use the badges in each week's README). To run them locally:

```bash
git clone -b 27s_harbour https://github.com/girafe-ai/ml-course.git
cd ml-course
poetry install   # Python 3.11, versions pinned in poetry.lock (includes ipykernel)
```

Then choose the Poetry environment as the kernel in VS Code or Jupyter.