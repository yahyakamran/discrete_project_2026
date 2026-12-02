# Finding Network Motifs in an Email Network

**CS1005 – Discrete Structures – Fall 2026**  
**Section B**

This project analyzes connected three-node directed communication patterns in the SNAP Email-Eu-core network. It selects two departments from the top 20 departments by internal directed-edge count, counts their 13 connected triad classes, generates degree-preserving randomized networks using directed double-edge swaps, and computes motif Z-scores.

> **Important provenance note:** The uploaded starting archive explicitly labelled its original `motifs.py` as a **“BENCHMARK / REFERENCE IMPLEMENTATION (instructor use)”** and its README as a reference solution. This revision preserves and refactors valid algorithms from that archive; it does not erase that provenance or establish that reuse is permitted by the course. Review `PROVENANCE.md` and confirm the instructor's rules before submitting. Do not claim inherited code as independently authored.

## Group information

| Member | Roll number |
|---|---|
| Muhammad Yahya Kamran | 25K-0874 |
| Muhammad Abdullah | 25I-0014 |

**Section:** B  
**Number of group members:** 2

## Group-specific parameters

The project calculates the group parameter from the last four digits of both roll numbers:

\[
R = 874 + 14 = 888
\]

The values are stated in the opening module docstring of `main.py` as required, and are calculated authoritatively in `config.py` (the displayed summary is not a second source of runtime values).

| Parameter | Calculation | Value |
|---|---|---:|
| Group parameter | `874 + 14` | **888** |
| Department-pair index | `R mod 190` | **128** |
| Top-20 positions | pair at index 128 in lexicographic `(i, j)` pairs | **(8, 13)** |
| Department A | `top20[8]` | determined from dataset at runtime |
| Department B | `top20[13]` | determined from dataset at runtime |
| Randomized networks | `20 + (R mod 31)` | **40 per department** |
| Swap attempts per network | `(5 + (R mod 6)) × original department edge count` | **5 × edges** |
| Random seed | `R` | **888** |

The positions `8` and `13` are zero-based indices into the sorted top-20 department list. They are **not** department IDs. The actual IDs are looked up dynamically from the dataset; the code never assumes that the selected IDs are `8` and `13`.

`config.py` includes assertions for the group size and all derived parameter values. `main.py` prints them before starting the dataset analysis.

## Dataset

Use the official SNAP **Email-Eu-core** static directed network:

- Dataset page: <https://snap.stanford.edu/data/email-Eu-core.html>
- Edge list: `email-Eu-core.txt.gz`
- Node-to-department labels: `email-Eu-core-department-labels.txt.gz`

The official dataset page describes 1,005 nodes, 25,571 directed edges, and 42 departments. Those are source-level dataset statistics, not a substitute for the cleaned counts printed by this program. The edge list represents a directed edge `u -> v` when person `u` sent at least one email to person `v`. Department labels in the supplied file are numeric IDs; it does not contain human-readable department names.

**The two official compressed dataset files are included in this ZIP under `data/`**, so the project can run offline with `python main.py --no-download`. If you replace or remove them, a normal run can download missing files from SNAP when network access is available.

## Installation

Python 3.9 or later is recommended.

```bash
python -m venv .venv
```

Activate it:

```bash
# Linux / macOS
source .venv/bin/activate

# Windows PowerShell
.venv\Scripts\Activate.ps1
```

Install the plotting dependency:

```bash
python -m pip install -r requirements.txt
```

The graph loading, triad classification, census, randomization, and Z-score calculations use the Python standard library. Matplotlib is used to generate the chart. NetworkX is not used by the project algorithms.

## Run the project

From the project root:

```bash
python main.py
```

Optional paths:

```bash
python main.py --data-dir ./data --output-dir ./outputs
```

To require the dataset to already be present:

```bash
python main.py --no-download
```

The full production run uses exactly 40 randomized networks per selected department and five swap attempts per original department edge. There are no command-line overrides for the assignment's group parameters.

## Project structure

```text
discrete_project_2026/
├── README.md
├── PROVENANCE.md
├── COMPLIANCE_AUDIT.md
├── .gitignore
├── requirements.txt
├── config.py
├── motifs.py
├── main.py
├── data/
│   ├── email-Eu-core.txt.gz
│   └── email-Eu-core-department-labels.txt.gz
├── outputs/
│   ├── department_parameters.txt
│   ├── triad_counts.csv
│   ├── zscores.csv
│   └── zscores.png
└── tests/
    ├── test_config.py
    ├── test_motifs.py
    ├── test_pipeline.py
    └── test_reporting.py
```

## Implementation overview (T1–T8)

### T1 — Dataset loading and preprocessing

`motifs.load_graph()` reads the gzip-compressed SNAP edge list and department labels. It preserves edge direction, discards self-loops, removes duplicate directed edges, and records how many records were removed. `top20_departments()` counts only edges whose endpoints have the same department label. Departments are sorted by descending internal edge count, with smaller department ID used as the tie-breaker.

The program prints the top-20 ranking and selects the actual department IDs at positions `top20[8]` and `top20[13]`.

### T2 — Induced department subgraphs

`induced_subgraph()` retains every labelled member of the selected department, including members with no internal edges, and includes only directed edges whose source and target both belong to that department. Assertions in `run_department()` check that no external endpoint is included. Direction is never converted to an undirected edge in the stored graph; the undirected neighbour relation is used only to discover connected candidate triples.

### T3 — Directed triad classification

For three distinct nodes, there are six possible directed arcs. The implementation uses the assignment's bit order:

| Bit | Directed edge |
|---:|---|
| 0 | `0 -> 1` |
| 1 | `0 -> 2` |
| 2 | `1 -> 0` |
| 3 | `1 -> 2` |
| 4 | `2 -> 0` |
| 5 | `2 -> 1` |

It builds the six-bit integer for each of the six node permutations, takes the minimum as the canonical code, and maps that code to the assignment's class number:

| Class | Canonical code |
|---:|---:|
| 1 | 3 |
| 2 | 6 |
| 3 | 7 |
| 4 | 10 |
| 5 | 11 |
| 6 | 15 |
| 7 | 21 |
| 8 | 23 |
| 9 | 25 |
| 10 | 27 |
| 11 | 30 |
| 12 | 31 |
| 13 | 63 |

A disconnected three-node configuration returns `None`; only connected triads are counted in T4.

**Manually worked example (Class 1):** Consider three nodes labelled `0, 1, 2` with arcs `0 -> 1` and `0 -> 2` only. Under the required bit order, bit 0 and bit 1 are set, giving:

\[
code = 2^0 + 2^1 = 1 + 2 = 3
\]

The minimum code over all six permutations is also 3, so the triad is **Class 1**.

### T4 — Connected triad census

`triad_census()` does not enumerate every combination of three nodes. It builds in- and out-neighbour sets, treats their union as the underlying undirected neighbour set, and for each node enumerates pairs of distinct neighbours. Each resulting three-node set is normalized and inserted into a set, so a connected triple discovered from multiple centres is counted exactly once. Each unique triple is classified by the project's own `triad_class()` implementation and tallied in a 13-element vector, including zero counts.

### T5 — Degree-preserving directed randomization

`randomize()` performs the assignment's directed double-edge swap. For two distinct current edges `(a,b)` and `(c,d)`, it proposes `(a,d)` and `(c,b)`. It rejects the attempt when either new edge would be a self-loop or either proposed edge already exists. Rejected attempts still consume one iteration.

The graph is copied from the original department edge set for every randomized network. A single `random.Random(888)` stream is advanced across the 40 A networks and then the 40 B networks, which makes the entire run reproducible. The initial edge list is sorted before sampling so the seeded run does not depend on Python's hash-based set iteration order. Assertions verify graph simplicity, edge count, and every node's in- and out-degree, including department members with zero internal degree.

Why the degree sequence is preserved: `a` loses one outgoing edge and gains one; `c` loses one outgoing edge and gains one. `b` loses one incoming edge and gains one; `d` loses one incoming edge and gains one. No other node's degree changes.

### T6 — Motif Z-scores

For each of the 13 classes, the program computes the mean and **population** standard deviation over the 40 randomized census values:

\[
Z = \frac{N(G)-\mu}{\sigma}
\]

If the population standard deviation is zero, the project reports `Z = 0`. Classification uses the strict assignment thresholds:

- Motif: `Z > 2`
- Anti-motif: `Z < -2`
- Neither: `-2 <= Z <= 2`

Separate result rows are written for Department A and Department B.

### T7 — Visualization

After the full run, Matplotlib writes `outputs/zscores.png`. The chart has two bars per triad class, one for each selected department, dashed horizontal reference lines at `Z = +2` and `Z = -2`, axis labels, a legend, and a title containing `R=888` and both actual department IDs.

### T8 — Communication-pattern comparison

The generated README section compares the actual computed motif and anti-motif class sets for the two departments. Class 8 (canonical code 23) is a reciprocal-centre pattern: one participant exchanges messages in both directions with each of two other participants, while the outer pair has no tie. Class 13 (canonical code 63) is a fully reciprocal triad where all three pairs exchange messages in both directions.

The interpretation is relative to the degree-preserving null model. A motif indicates overrepresentation beyond the observed degree sequence; it is not evidence by itself of a person's role, relationship, message content, or a causal explanation. The generated analysis uses actual computed Z-scores and avoids guessing results when the dataset has not been run.

## Automated tests

Run the tests using only the Python standard library:

```bash
python -m unittest discover -s tests -v
```

The tests cover group parameter derivation, canonical codes, all 13 triad classes and permutations, disconnected triads, exactly-once connected-triple counting, the neighbour-pair census against a small brute-force test oracle, directed swap validity, deterministic seeding, in/out-degree preservation, dataset parsing on a temporary fixture, population standard deviation, Z-score calculation, zero-standard-deviation handling, and classification thresholds. A full-pipeline integration test uses a temporary synthetic 20-department dataset to verify dynamic selection, exactly 40 random networks per selected department, five swap attempts per original edge, CSV generation, parameter logging, and PNG chart generation. This synthetic fixture is strictly a test; it is not used as assignment data or reported as project results.

The brute-force triple enumeration is used only as a test oracle on tiny synthetic graphs; the production `triad_census()` uses the required neighbour-pair procedure. Tests can be run with either `python -m unittest discover -s tests -v` or `python -m pytest -q` (pytest is not required by the project).

## Generated files

A successful full run writes:

| File | Contents |
|---|---|
| `outputs/triad_counts.csv` | Real triad counts for both selected departments |
| `outputs/zscores.csv` | Original count, randomized mean, population SD, Z-score, and classification for each department/class |
| `outputs/department_parameters.txt` | R, derived parameters, actual selected department IDs, node/edge counts, and preprocessing totals |
| `outputs/zscores.png` | Grouped Z-score chart using the computed results |

The same run updates the generated-results section below in this README with the selected department IDs, actual tables, chart link, and computed communication comparison.

## Computed results for the current source ZIP

The following results were regenerated by running `python main.py --no-download` against the two official SNAP dataset files included in this ZIP. The generated CSV files, parameter log, chart, and this section were updated by that run.

<!-- BEGIN GENERATED RESULTS -->

## Computed results for this dataset run

These values are populated by `python main.py` from the official SNAP files. Department labels in the source are numeric department IDs; the dataset does not provide human-readable department names.

- Raw directed edge records: **25571**
- Removed self-loops: **642**
- Removed duplicate directed edges: **0**
- Clean directed edges: **24929**
- Labelled nodes: **1005**
- Top-20 department IDs and internal-edge counts: `14:1506, 4:1167, 7:679, 21:601, 1:502, 10:472, 17:441, 0:426, 15:357, 11:339, 19:306, 13:279, 16:236, 36:208, 5:147, 9:146, 8:134, 22:118, 37:99, 20:70`
- Department A: **15** (top20[8]), **55** nodes, **357** internal edges
- Department B: **36** (top20[13]), **22** nodes, **208** internal edges

### Real triad census

| Class | Department A (ID 15) | Department B (ID 36) |
|---|---|---|
| 1 | 232 | 42 |
| 2 | 176 | 10 |
| 3 | 602 | 199 |
| 4 | 200 | 0 |
| 5 | 45 | 8 |
| 6 | 52 | 34 |
| 7 | 434 | 39 |
| 8 | 485 | 140 |
| 9 | 1 | 0 |
| 10 | 73 | 14 |
| 11 | 52 | 4 |
| 12 | 242 | 133 |
| 13 | 145 | 187 |

### Z-score tables

| Department | Class | Original | Random mean | Population SD | Z-score | Classification |
|---|---|---|---|---|---|---|
| A (ID 15) | 1 | 232 | 392.250000 | 28.438310 | -5.635004 | Anti-motif |
| A (ID 15) | 2 | 176 | 534.500000 | 56.666569 | -6.326482 | Anti-motif |
| A (ID 15) | 3 | 602 | 628.525000 | 19.512800 | -1.359364 | Neither |
| A (ID 15) | 4 | 200 | 341.400000 | 29.767264 | -4.750185 | Anti-motif |
| A (ID 15) | 5 | 45 | 131.725000 | 22.302452 | -3.888586 | Anti-motif |
| A (ID 15) | 6 | 52 | 83.425000 | 9.200238 | -3.415673 | Anti-motif |
| A (ID 15) | 7 | 434 | 472.125000 | 27.856047 | -1.368644 | Neither |
| A (ID 15) | 8 | 485 | 213.700000 | 30.771090 | 8.816717 | Motif |
| A (ID 15) | 9 | 1 | 29.725000 | 6.741615 | -4.260848 | Anti-motif |
| A (ID 15) | 10 | 73 | 157.950000 | 15.814471 | -5.371662 | Anti-motif |
| A (ID 15) | 11 | 52 | 90.675000 | 11.316774 | -3.417493 | Anti-motif |
| A (ID 15) | 12 | 242 | 235.975000 | 15.470112 | 0.389461 | Neither |
| A (ID 15) | 13 | 145 | 86.125000 | 12.383835 | 4.754181 | Motif |
| B (ID 36) | 1 | 42 | 57.850000 | 4.384917 | -3.614663 | Anti-motif |
| B (ID 36) | 2 | 10 | 40.350000 | 7.346938 | -4.130973 | Anti-motif |
| B (ID 36) | 3 | 199 | 188.275000 | 6.844660 | 1.566915 | Neither |
| B (ID 36) | 4 | 0 | 7.900000 | 2.973214 | -2.657058 | Anti-motif |
| B (ID 36) | 5 | 8 | 19.075000 | 5.312191 | -2.084827 | Anti-motif |
| B (ID 36) | 6 | 34 | 53.575000 | 5.928269 | -3.301976 | Anti-motif |
| B (ID 36) | 7 | 39 | 45.450000 | 6.468964 | -0.997068 | Neither |
| B (ID 36) | 8 | 140 | 63.050000 | 13.053639 | 5.894908 | Motif |
| B (ID 36) | 9 | 0 | 6.500000 | 3.049590 | -2.131434 | Anti-motif |
| B (ID 36) | 10 | 14 | 49.400000 | 8.377947 | -4.225379 | Anti-motif |
| B (ID 36) | 11 | 4 | 14.350000 | 3.745330 | -2.763441 | Anti-motif |
| B (ID 36) | 12 | 133 | 179.350000 | 10.713426 | -4.326347 | Anti-motif |
| B (ID 36) | 13 | 187 | 148.050000 | 8.291411 | 4.697632 | Motif |

### Communication-pattern comparison

Both departments have 2 motif classes; Department A has the larger combined Z-score excess above the +2 threshold (9.571 vs 6.593).

- Department A (ID 15): motif classes 8, 13; anti-motif classes 1, 2, 4, 5, 6, 9, 10, 11; highest overall Z-score is class 8 (Z=8.816717).
- Department B (ID 36): motif classes 8, 13; anti-motif classes 1, 2, 4, 5, 6, 9, 10, 11, 12; highest overall Z-score is class 8 (Z=5.894908).

Reciprocal communication patterns:
- Class 8 (canonical code 23; a reciprocal centre connected mutually to two non-connected outer nodes): Department A is Motif (Z=8.816717); Department B is Motif (Z=5.894908).
- Class 13 (canonical code 63; all three node pairs communicate in both directions): Department A is Motif (Z=4.754181); Department B is Motif (Z=4.697632).

Interpretation: a positive Z-score above +2 means the directed triad appears more often than in the degree-preserving randomized baseline; a Z-score below -2 means it appears less often. Because each randomized network preserves every node's in-degree and out-degree, differences indicate a triad arrangement beyond what those degree totals alone explain. The directed classes also distinguish sender-to-receiver orientation. These are structural observations only: they do not reveal message content, intent, social roles, or causation.

### Chart

![Computed department Z-scores](outputs/zscores.png)

The chart and tables are reproducible outputs from the exact run recorded in `outputs/department_parameters.txt`.

<!-- END GENERATED RESULTS -->

## Contributions

The supplied ZIP does not contain reliable evidence of each member's individual work allocation. Before submission, both members should replace the entries below with truthful descriptions of work they actually completed and can explain.

| Member | Actual contribution (complete before submission) |
|---|---|
| Muhammad Yahya Kamran (25K-0874) | To be completed and confirmed by the member. |
| Muhammad Abdullah (25I-0014) | To be completed and confirmed by the member. |

## Final pre-submission checklist

The following items are **not completed by this ZIP** and must be handled by the group:

1. Resolve the benchmark/reference-code provenance issue with the instructor/course policy. If independent implementation is required, replace the inherited core algorithms with genuinely independently authored implementations and retest them. Do not remove or conceal the provenance disclosure.
2. Replace both contribution-table placeholders with accurate descriptions confirmed by each member.
3. Confirm the assignment's required first-slide parameter statement and include the same R and derived values in the presentation.
4. Record the required 4–8 minute unlisted presentation, with both members participating and appearing on webcam if required.
5. Push the final reviewed files to GitHub, then ensure the submitted ZIP matches that commit.
6. Submit the repository link and final commit hash through the required course channel.

The real-data analysis and automated tests have been run for this package; external presentation, GitHub push, and course submission are not performed by this ZIP.
