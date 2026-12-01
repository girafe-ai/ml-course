# Machine Learning Fundamentals: YMLS Uzbekistan, fall 2026

The fall 2026 course of Yandex ML School (YMLS) Uzbekistan. Lecturer and author of the materials:
Makhmudjon Sodikov. Materials are in English, and new weeks appear as the course goes.

| Week | Topic | Materials |
| --- | --- | --- |
| 1 | Intro to ML + k Nearest Neighbors | [week0_01_intro_and_knn](week0_01_intro_and_knn) |
| 2 | Maximum Likelihood + Linear Regression | [week0_02_mle_and_linear_regression](week0_02_mle_and_linear_regression) |
| 3 | Regularisation + Model Validation | [week0_03_regularisation_and_validation](week0_03_regularisation_and_validation) |
| 4 | Linear Classification + Logistic Regression | [week0_04_logistic_regression](week0_04_logistic_regression) |
| 5 | Classification Metrics + Optimisation Methods | [week0_05_metrics_and_optimisation](week0_05_metrics_and_optimisation) |
| 6 | Decision Trees | [week0_06_decision_trees](week0_06_decision_trees) |
| 7 | Ensembles | [week0_07_ensembles](week0_07_ensembles) |
| 8 | SVM + Kernels | [week0_08_svm_and_kernels](week0_08_svm_and_kernels) |
| 9 | Model Selection + Hyperparameter Tuning | [week0_09_model_selection](week0_09_model_selection) |
| 10 | Clustering | [week0_10_clustering](week0_10_clustering) |
| 11 | PCA + SVD | [week0_11_pca_and_svd](week0_11_pca_and_svd) |

| Homework | Topic | Deadline | Materials |
| --- | --- | --- | --- |
| Homework 1 | kNN from scratch | 20 November | [assignment01_knn](homeworks/assignment01_knn) |
| Homework 2 | A decision tree from scratch | 2 December, 19:00 | [assignment02_decision_tree](homeworks/assignment02_decision_tree) |
| Lab 1 | Matrix derivatives, an ML pipeline, SVM and kernels | 4 December, 19:00 | [lab01_ml_pipeline](homeworks/lab01_ml_pipeline) |
| Homework 3 | k-means and PCA from scratch | 7 December, 19:00 | [assignment03_unsupervised](homeworks/assignment03_unsupervised) |
| Lab 2 | Tuning, clustering and embeddings | 9 December, 19:00 | [lab02_tuning_clustering_embeddings](homeworks/lab02_tuning_clustering_embeddings) |

Interactive pages and quizzes: links in the course chat.

## Setup

The notebooks run in Google Colab as they are (use the badges in each week's README). To run them locally:

```bash
git clone -b 26f_ymls_uz https://github.com/girafe-ai/ml-course.git
cd ml-course
poetry install   # Python 3.11, versions pinned in poetry.lock (includes ipykernel)
```

Then choose the Poetry environment as the kernel in VS Code or Jupyter.

## Previous runs

- Fall 2025, YMLS Uzbekistan: [`25f_ymls_uz`](https://github.com/girafe-ai/ml-course/tree/25f_ymls_uz)
- Spring 2026, YMLS Uzbekistan, deep learning: [`26s_ymls_uz`](https://github.com/girafe-ai/ml-course/tree/26s_ymls_uz)
- Fall 2026, MIPT: [`26f_mipt`](https://github.com/girafe-ai/ml-course/tree/26f_mipt)
