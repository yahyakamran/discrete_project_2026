"""Fixed project configuration for CS1005 Fall 2026, Section B.

Group parameters are derived from the two official roll numbers below.  The
selected department IDs are intentionally NOT hard-coded: they depend on the
ranked department list computed from the SNAP dataset at runtime.
"""

from itertools import combinations
from pathlib import Path

MEMBERS = [
    {"name": "Muhammad Yahya Kamran", "roll_number": "25K-0874"},
    {"name": "Muhammad Abdullah", "roll_number": "25I-0014"},
]

SECTION = "B"

# The last four digits are the numeric suffix after the hyphen in each roll no.
R = sum(int(member["roll_number"].split("-")[-1]) for member in MEMBERS)

PAIR_INDEX = R % 190
ALL_TOP20_PAIRS = tuple(combinations(range(20), 2))
DEPARTMENT_INDICES = ALL_TOP20_PAIRS[PAIR_INDEX]

NUM_RANDOM_NETWORKS = 20 + (R % 31)
SWAP_FACTOR = 5 + (R % 6)
RANDOM_SEED = R

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
OUTPUT_DIR = BASE_DIR / "outputs"
EDGES_FILENAME = "email-Eu-core.txt.gz"
DEPARTMENTS_FILENAME = "email-Eu-core-department-labels.txt.gz"

# Guard against accidental edits or accidental use of the assignment example.
assert len(MEMBERS) == 2
assert R == 888
assert PAIR_INDEX == 128
assert DEPARTMENT_INDICES == (8, 13)
assert NUM_RANDOM_NETWORKS == 40
assert SWAP_FACTOR == 5
assert RANDOM_SEED == 888


def parameters_as_dict():
    """Return the group-derived parameters in a serialization-friendly form."""
    return {
        "members": MEMBERS,
        "section": SECTION,
        "R": R,
        "pair_index": PAIR_INDEX,
        "department_indices": DEPARTMENT_INDICES,
        "num_random_networks": NUM_RANDOM_NETWORKS,
        "swap_factor": SWAP_FACTOR,
        "random_seed": RANDOM_SEED,
    }
