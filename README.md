# When should a voting tree change its root?

Research data and verification code for *When should a voting tree change its root? Communication costs of exact multiclass decisions with review* by Xiaotang Yang and Junsheng Wang. Version 1.0.0. See [CITATION.cff](CITATION.cff) for the dataset citation.

## Main comparison

At a threshold of eight votes out of ten, each batch contains 32 panels evaluated on the same 106 tree shapes. The root eccentricity may exceed the tree radius by at most one hop. These are application bytes, including eight bytes per packet for headers, summed across batches and trees with learned prefix replies.

| Dataset | Batches | Full counts F | Class at the full-count root M | Class at its own root P | Saving (95% interval) |
| --- | ---: | ---: | ---: | ---: | ---: |
| FER+ | 52 | 1,821,858 | 1,765,084 | 1,715,188 | 5.86% (5.55 to 6.16) |
| Digits | 16 | 558,687 | 553,439 | 550,232 | 1.51% (1.33 to 1.69) |

The saving is 100(F − P)/F. Changing the report accounts for 100(F − M)/F percentage points and moving the root for 100(M − P)/F. Each paired bootstrap draw resamples whole batches within each split, keeping all trees and methods together. Tree shapes are repeated measurements of the same panels. Intervals use 5,000 draws. The exploratory distance heuristic maximizes total distance within the same hop constraint.

## Data tables

The seven tables are UTF-8 CSV files with headers. FER denotes FER+. Batch indices start at one and tree and vertex indices at zero.

| File | Rows | Contents |
| --- | ---: | --- |
| [batch_tree_costs.csv](batch_tree_costs.csv) | 7,208 | One row per dataset, batch and tree. The three costs F, M and P are given separately for prefix and fixed-width replies at the eight-vote threshold. |
| [tree_shapes.csv](tree_shapes.csv) | 106 | Canonical parenthesis string, edge list, maximum degree and leaf count. Number vertices by opening parenthesis from left to right. Each pair in the edge list is an undirected edge. |
| [batch_costs.csv](batch_costs.csv) | 68 | Prefix-reply totals across trees, including the distance heuristic. The resampling unit for Tables 2 and 3. |
| [tree_costs.csv](tree_costs.csv) | 212 | Prefix-reply totals across batches and the three root choices for each dataset and tree. |
| [paired_effects.csv](paired_effects.csv) | 10 | Paired effects and 95% limits in percentage points. The fitted-minus-distance contrast is the additional saving relative to using the heuristic, with F as denominator. |
| [thresholds.csv](thresholds.csv) | 10 | Coverage and communication savings at five vote thresholds on the same panels. Exploratory. |
| [fixed_width_grid.csv](fixed_width_grid.csv) | 480 | Model-based sensitivity analysis. Each cell gives equal weight to path, star, binary and recursive tree families. |

For the fixed-width grid, `n` is panel size, `k` is class count, `b` is batch size, `pct` specifies the threshold as a percentage of n rounded up to a vote count, and `slack` is the additional hop allowance. Costs are bytes per batch. The fields `gain`, `reroot` and `ip` are fractions. The last includes a modeled 28 extra bytes per packet. These calculations use no observed votes.

## Sources and scope

Data sources include [FER+](https://github.com/microsoft/FERPlus), [CIFAR-10H](https://github.com/jcpeterson/cifar-10h), [CUBAM Bluebirds](https://github.com/welinder/cubam/tree/fe5ba700f1adbb489c69af311558d64370d73d36/demo/bluebirds), and [UCI Optical Recognition of Handwritten Digits](https://doi.org/10.24432/C50P49) via [scikit-learn 1.5.2](https://doi.org/10.5281/zenodo.13749328). The study uses a new partition of the 1,797 rows included with scikit-learn. The upstream repositories govern access to their original data.

The release contains derived communication costs and aggregate statistics. It excludes original images, individual votes, training examples, per-example identifiers and packet archives. The released data support checks of the reported aggregates and figures. Retraining the models, fitting new codes or replaying raw packets requires additional inputs and software outside this release. The repository's [license](LICENSE) does not change the terms of the upstream datasets.

## Verification

Use a clean checkout with Python 3.12 or newer, without optimization flags. Run these commands from the repository root with the standard library.

```sh
python -B verify_data.py
python -B -m experiments.kbs_tables
python -B -m experiments.kbs_contrasts audit
python -B -m unittest discover -s tests -p test_kbs_refinement.py -v
```

The first command checks the distributed file hashes, batch and tree totals, threshold results and grid calculations. The second prints Tables 2–4 and checks the scale medians. The third recomputes paired intervals. The last checks small instances and the counterexample by enumeration.

To rebuild the [five vector figures](paper/kbs/figures), run the following command in a separate copy with NumPy and Matplotlib installed. The versions used for verification were NumPy 1.26.4 and Matplotlib 3.9.2. Regeneration overwrites the PDFs and can change their hashes.

```sh
python -B -m experiments.kbs_figures
```

## Reading the results

* `results/kbs_contrasts/batches.json` has one row per batch of 32 panels. Each row sums application bytes over all 106 shapes for four arms in order. These are complete counts at their fitted root, classes at the same root, classes at their own fitted root, and classes at the feasible root maximizing the sum of distances. Every comparison uses per-item learned replies and the same radius allowance of one additional hop. FER consists of 47 private batches followed by five public batches. Digits has 16 batches.
* `results/kbs_contrasts/summary.json` gives the estimate, lower limit and upper limit in percentage points of the full-count cost. The fitted-versus-distance comparison is exploratory. The bootstrap uses the same sampled batch indices across all methods and shapes.
* `results/reply_trial` contains the FER+ retrospective summary, confirmation summary and per-tree profiles. The field `previous` uses width replies and `conditional` uses learned prefix replies. Gains in the original summaries are fractions. `center`, `plus` and `free` mean minimum eccentricity, minimum plus one and unrestricted. The confirmation comparison uses `conditional.plus`.
* `results/ensemble_trial` and `results/digit_replies` contain the Digits width study and the additional learned-reply analysis. The digits split is by row.
* `results/block_replies` compares joint arithmetic replies using fixed prefix-selected roots. `results/threshold_audit` covers thresholds, fixed classifier rotations and the distance heuristic. `results/scale_grid` holds fixed-width calculations over 480 parameter combinations. They are descriptive checks.
* `results/fer_udp`, `results/placement`, `results/rdpv_trial` and `results/decision_transfer` describe earlier comparisons. Any timing numbers are local diagnostics. The decision-transfer extract includes only the aggregate binary comparison.
* [SHA256SUMS.txt](SHA256SUMS.txt) covers every distributed file except itself. The manifest applies to the original distributed files, before any local regeneration.
