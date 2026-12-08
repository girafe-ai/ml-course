# Day 7: Hyperparameter tuning and Feature Engineering Recap

Lecture slides: [`2026_ml_lect007_hyperopt_features.pdf`](2026_ml_lect007_hyperopt_features.pdf)

The lecture is about the settings that training does not choose. 
Bias and variance show up in validation and learning curves.
Grid search, random search, Bayesian optimisation and successive halving
look for good hyperparameters, and nested cross-validation says how good
the result really is. The lecture ends with features, pipelines and leakage.

## Seminar notebook

| Notebook | Practice |
| --- | --- |
| Model selection using optuna | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/girafe-ai/ml-course/blob/27s_harbour/week0_07_hyperopt_features/day07_using_optuna_and_hyperopt.ipynb) |
| (Extra) An example of stacking for multiple models | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/girafe-ai/ml-course/blob/27s_harbour/week0_07_hyperopt_features/day07_plot_stack_predictors.ipynb) |
| SHAP for Regression | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/shap/shap/blob/main/notebooks/tabular_examples/model_agnostic/Diabetes%20regression.ipynb)
| SHAP for Classification | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/shap/shap/blob/main/notebooks/tabular_examples/model_agnostic/Iris%20classification%20with%20scikit-learn.ipynb)