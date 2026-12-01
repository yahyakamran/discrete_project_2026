# CS1005 project compliance audit

This is a source-package audit based on the uploaded ZIP and the assignment requirements provided by the group. The original archive did not include the SNAP data files or a `.git` directory. Runtime DNS/network access to the SNAP host was unavailable in this session, so dataset-dependent results and the real-data full run are pending. No department IDs or motif statistics are fabricated.

| Requirement | Description | Relevant files | Verification performed | Status | Remaining action |
|---|---|---|---|---|---|
| Repository | Inspect the uploaded source and existing artefacts | Original ZIP; `README.md`; `motifs.py`; `requirements.txt`; `.gitignore` | Original archive contained `motifs.py`, `README.md`, `requirements.txt`, `.gitignore`, and an old `zscores.png`; no tests/config/entry point/data/`.git` directory | Partial | Git history and authorship cannot be checked without repository metadata or connected GitHub access |
| T1 | Load directed graph; remove loops/duplicates; rank departments by internal edges and tie-break by ID | `motifs.py`; `main.py`; `tests/test_motifs.py` | Parser fixture checks duplicate/loop handling and direction; department sort tested; data-driven pipeline not run on SNAP | Implemented; real-data verification pending | Run with the two official files in `data/` |
| T2 | Build induced subgraphs and retain isolates; exclude external endpoints | `motifs.py`; `tests/test_motifs.py`; `tests/test_pipeline.py` | Unit fixture verifies induced members and edge endpoints; synthetic full-pipeline fixture verifies department graph construction | Implemented; SNAP verification pending | Confirm actual department node/edge counts on SNAP |
| T3 | Canonicalize all six permutations and classify the 13 prescribed connected codes | `motifs.py`; `tests/test_motifs.py` | All 13 canonical codes and all six label permutations per class tested; disconnected patterns return `None` | Pass in unit tests | No code action; disclose source provenance per course policy |
| T4 | Count connected triads via neighbour-pair enumeration; deduplicate each connected triple; do not enumerate all triples in production | `motifs.py`; `tests/test_motifs.py` | Every canonical class tested; multiple-centre triple test; neighbour-pair result compared with a brute-force oracle on tiny test graphs | Pass in unit tests | Run census on the actual SNAP department graphs |
| T5 | Generate exactly 40 random networks per department; 5 × original edges attempts; seed 888; restart from original; preserve simple graph and degrees | `config.py`; `motifs.py`; `main.py`; `tests/test_motifs.py`; `tests/test_pipeline.py` | Randomizer checks graph simplicity and exact in/out degrees; dedicated test verifies 40 calls all receive the unchanged original graph and each uses 5 × edge-count attempts; integration test verifies 40 per department on synthetic data | Pass in synthetic/unit tests | Execute the same experiment with actual SNAP department graphs |
| T6 | Compute class-wise mean, population SD, Z-score, zero-SD rule, and strict thresholds | `motifs.py`; `main.py`; `tests/test_motifs.py` | Population SD, Z-score, zero-SD behavior, and strict ±2 boundaries tested | Pass in unit tests | Produce actual results from SNAP |
| T7 | Grouped bars for classes 1–13; ±2 dashed thresholds; title includes R=888 and actual department IDs | `main.py`; `tests/test_pipeline.py` | Synthetic end-to-end test verified PNG generation; chart code supplies two series, thresholds, labels, legend, and dynamic IDs in title | Implemented; real-results chart pending | Inspect `outputs/zscores.png` generated from SNAP data |
| T8 | Compare departments using computed motifs/anti-motifs and discuss directed/reciprocal communication | `main.py`; generated-results block in `README.md` | Reporting code derives class lists and Z-scores from computed results, and explicitly reports classes 8 and 13 | Implemented as a data-driven report; real-data interpretation pending | Review the generated interpretation after SNAP run |
| Configuration | Exact group identities, Section B, R=888, pair index 128, positions (8,13), 40 networks, factor 5, seed 888 | `config.py`; `tests/test_config.py` | Assertions and unit tests check each derived value and confirm pair positions are indices, not department IDs | Pass | None |
| Documentation | Methods, worked example, setup, architecture, results placeholders, and contributions | `README.md`; `PROVENANCE.md`; `COMPLIANCE_AUDIT.md` | Reviewed against the supplied checklist; actual results and contribution statements are explicitly left pending | Partial pending real run/member input | Run analysis and enter honest contributions for both members |
| Tests | Algorithm and pipeline validation | `tests/` | `python -m pytest -q`: **28 passed, 109 subtests passed**. `python -m unittest discover -s tests -v`: **28 tests passed**. The end-to-end test uses synthetic test data only. | Pass for unit/synthetic checks | Re-run on the target machine after adding SNAP files |
| Submission | Dataset, final outputs, recorded presentation, ZIP/GitHub commit match, links and hash | Manual course submission | This package deliberately excludes dataset files and does not push to GitHub or create external submission artefacts | Not completed | Complete the manual tasks listed in `README.md` |

## Bugs and corrections found during this repair

- The initial project ZIP had only a single script, an old README, an old `zscores.png`, and requirements; it lacked a dedicated configuration module, entry point, and automated tests.
- The old script and README were labelled as an instructor benchmark/reference implementation, instructed readers not to copy it as a submission, and contained worked R=6691 material. The current README/configuration uses R=888; the old chart is excluded from the code package. See `PROVENANCE.md` for the unresolved source-use issue.
- During an actual synthetic end-to-end pipeline run, an inconsistent parameter key (`num_networks` in `main.py` versus `num_random_networks` in `motifs.py`) prevented execution. This was corrected, and the integration test now covers the complete pipeline.
- Randomization was hardened to accept one-shot edge iterables without trying to call `len()` on the exhausted input.
- The CLI now reports missing dataset or download errors in a short actionable message rather than dumping an implementation traceback.
- The generated department comparison now uses actual motif-class counts and summed excess above the +2 threshold, and reports computed status/Z-scores for reciprocal-centre class 8 and fully reciprocal class 13.

## Verification limits

- `python -m pytest -q`: **28 passed, 109 subtests passed**.
- `python -m unittest discover -s tests -v`: **28 tests passed**.
- A temporary synthetic-dataset integration test completed both department pipelines with 40 randomized networks each and generated CSV, parameter log, and PNG files in a temporary directory. These synthetic results are not assignment results and are not included in the package.
- The real-data run has **not** been performed. The SNAP `.txt.gz` files were absent and could not be downloaded because DNS/network access was unavailable. Consequently the actual selected department IDs, counts, Z-scores, final chart, and communication comparison remain unverified until you run with the official data.
- The old archive did not include `.git` metadata; commit authorship/history is unknown and was not guessed.

## Academic-integrity issue requiring your decision

The uploaded starting implementation explicitly described itself as an instructor benchmark/reference solution and said not to copy it as a submission. This package retains that disclosure in `PROVENANCE.md`. Confirm with the instructor/course policy whether reuse is permitted and what acknowledgement or reimplementation is required. Do not remove this disclosure to disguise code provenance.
