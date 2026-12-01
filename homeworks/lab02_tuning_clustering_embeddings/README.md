# Lab 2: tuning, clustering and embeddings

Three parts on the last weeks of the course: choosing and tuning a model without fooling yourself, finding
structure in data without labels, and searching texts by meaning. Each part is graded on its own, so you can
hand in one, two or all three.

| Part | Topic | Points | Notebook |
| --- | --- | --- | --- |
| 1 | Model selection and tuning: a leakage trap, grid against random search, validation and learning curves, successive halving, nested cross-validation | 10 | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/girafe-ai/ml-course/blob/26f_ymls_uz/homeworks/lab02_tuning_clustering_embeddings/lab02_part1_model_selection.ipynb) |
| 2 | Clustering and dimensionality reduction: PCA and t-SNE, k-means, agglomerative clustering and DBSCAN, customer segments | 10 | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/girafe-ai/ml-course/blob/26f_ymls_uz/homeworks/lab02_tuning_clustering_embeddings/lab02_part2_clustering_and_pca.ipynb) |
| 3 | Embeddings and vector search: TF-IDF, LSA, sentence embeddings, an IVF index by hand; bonus: naive Bayes | 10, bonus up to 3 | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/girafe-ai/ml-course/blob/26f_ymls_uz/homeworks/lab02_tuning_clustering_embeddings/lab02_part3_embeddings_and_search.ipynb) |

The lab is out of 30. The bonus in part 3 (naive Bayes, after the lecture on 8 December) makes up for points
lost elsewhere, and the total is capped at 30.

## Hand-in

- Push your notebooks to a GitHub repository of your own.
- On the course platform, sign up for the defence of Lab 2 and add the link to the repository. The sign-up
  opens on Tuesday 8 December at 16:00, and the bot reminds you two hours before.
- The deadline is Wednesday 9 December at 19:00. The sign-up closes then, and after that you can no longer
  change the link. The defence is in the class on 9 December, after the consultation: an assistant runs your
  notebooks and asks about them.

## Data

All four files are from the UCI Machine Learning Repository, licensed CC BY 4.0:

- `adult_income.csv.gz`: 8,000 random rows of the Adult data (Becker and Kohavi, 1996,
  [doi:10.24432/C5XW20](https://doi.org/10.24432/C5XW20)).
- `dry_beans.csv.gz`: 2,000 beans of the Dry Bean data, stratified over the 7 varieties (Koklu and Ozkan, 2020,
  [doi:10.24432/C50S4B](https://doi.org/10.24432/C50S4B)).
- `wholesale_customers.csv.gz`: the Wholesale customers data (Cardoso, 2013,
  [doi:10.24432/C5030X](https://doi.org/10.24432/C5030X)).
- `newsgroups6.csv.gz`: 4,500 posts from six groups of the 20 Newsgroups data, the "bydate" version that
  scikit-learn's `fetch_20newsgroups` downloads, with e-mail addresses, phone numbers, postal addresses and
  signatures removed
  ([doi:10.24432/C5C323](https://doi.org/10.24432/C5C323)).
